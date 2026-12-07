// Ashfall.Orders: ports of the Unity Edit Mode tests for the field orders, errands and the proof (FieldOrderTests,
// OpeningPacingTests, ArmourVestOrderTests, SalvageShopTests, WardenKitTests, BermsJourneyTests, IdentifyTests,
// CraftingSkillsToolsTests, CraftingProgressionPolishTests, SteadyHandsCraftTests, BenchStationTests: the FieldOrderProgress
// parts). Not ported, with reasons, are listed above each group.
#include "Tests/AshfallOrdersTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/World.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/FileManager.h"
#include "Loot/AshfallLootDrops.h"
#include "Misc/Guid.h"
#include "Tests/AutomationCommon.h"
#include "TimerManager.h"
#include "UI/AshfallUiSubsystem.h"

using namespace AshfallOrdersTests;

#define ORDERS_TEST(Name) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallOrders##Name, "Ashfall.Orders." #Name, AshfallTests::Flags) \
	bool FAshfallOrders##Name::RunTest(const FString& Parameters)

namespace AshfallOrdersTests
{
	/** FieldOrderTests Run.ProveVest: the vest order, proved at Standard. */
	void ProveVest(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("vest current"), Run.O().Current(), Vest);
		if (Run.P().Quantity(N(TEXT("field_vest"))) == 0) Give(T, Run.P(), { { N(TEXT("field_vest")), 1 } });
		StageIs(T, TEXT("vest prove"), Run.Stage(), EAshfallOrderStage::Prove);
		for (int32 I = 0; I < 3; I++) Run.O().NoteProofHit(Run.Model.Get(), Run.Pack.Get(), EAshfallCraftQuality::Standard);
		const TArray<const FAshfallFieldOrder*> Done = Run.Advance();
		T.TestTrue(TEXT("orders already met after it follow at once"), Done.Num() > 0 && Done[0]->Id == Vest);
	}

	/** 23 Nov 2026 (opening pacing): Steady Hands starts with the broken pistol, visits Brann first, then gathers the servo. */
	void SteadyHands(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("steady current"), Run.O().Current(), TEXT("order_steady_hands"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		const TArray<FAshfallItemStack>& Start = Run.O().Current()->StartItems;
		T.TestTrue(TEXT("start items"), Start.Num() == 1 && Start[0].ItemId == N(TEXT("scavenger_pistol_broken")));
		Give(T, Run.P(), { { N(TEXT("scavenger_pistol_broken")), 1 } });
		StageIs(T, TEXT("Brann strips the pistol before anything is gathered"), Run.Stage(), EAshfallOrderStage::Report);
		T.TestEqualSensitive(TEXT("dealer"), Run.Guidance(), FString(TEXT("dealer")));
		T.TestTrue(TEXT("objective names Brann"), Has(Run.Objective(), TEXT("Brann at Salvage")));
		T.TestFalse(TEXT("only the named colonist counts"), Run.O().NoteReport(TEXT("npc_mira")));
		T.TestTrue(TEXT("Brann"), Run.O().NoteReport(TEXT("npc_brann")));
		T.TestFalse(TEXT("once"), Run.O().NoteReport(TEXT("npc_brann")));
		StageIs(T, TEXT("gather"), Run.Stage(), EAshfallOrderStage::Gather);
		T.TestEqualSensitive(TEXT("depot"), Run.Guidance(), FString(TEXT("depot")));
		T.TestTrue(TEXT("collect list: ") + Run.Objective(), Has(Run.Objective(),
			TEXT("Collect for the Stabilised Pistol Grip:\n<color=#8C877A>• Scavenger's Broken Pistol 1/1</color>\n• Any servo 0/1\n• Scrap Alloy 0/2\n• Any tier-one nanites 0/2")));
		Give(T, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
		T.TestFalse(TEXT("nobody has to identify the servo any more"), Run.M().NeedsIdentifying(N(TEXT("droid_servo_damaged"))));
		StageIs(T, TEXT("already reported"), Run.Stage(), EAshfallOrderStage::Fabricate);
		Run.RunCraft(T, GripRecipe);
		T.TestEqual(TEXT("the broken pistol goes into the grip"), Run.P().Quantity(N(TEXT("scavenger_pistol_broken"))), 0);
		StageIs(T, TEXT("fit"), Run.Stage(), EAshfallOrderStage::Fit);
		T.TestFalse(TEXT("a shot before fitting is not the test fire"), Run.O().NoteShot(Run.Model.Get()));
		T.TestTrue(TEXT("fit grip"), Run.Fit(TEXT("grip_stabilised_pistol")));
		StageIs(T, TEXT("test fire"), Run.Stage(), EAshfallOrderStage::TestFire);
		T.TestEqual(TEXT("not yet"), Run.Advance().Num(), 0);
		T.TestTrue(TEXT("shot"), Run.O().NoteShot(Run.Model.Get()));
		T.TestEqual(TEXT("steady done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_steady_hands") }));
	}

	/** 23 Nov 2026: the Med Run errand, Tamsin's crate to Ossa. */
	void MedRun(FAutomationTestBase& T, FOrderRun& Run)
	{
		const FAshfallFieldOrder* O = Run.O().Errand(TEXT("order_med_run"));
		T.TestTrue(TEXT("deliver"), O && O->Goal == EAshfallFieldOrderGoal::Deliver);
		StageIs(T, TEXT("opens after Steady Hands"), Run.O().ErrandStage(O), EAshfallOrderStage::NotStarted);
		T.TestEqual(TEXT("opens"), Ids(Run.O().OpenErrands()), TArray<FString>({ TEXT("order_med_run") }));
		T.TestEqual(TEXT("once"), Run.O().OpenErrands().Num(), 0);
		StageIs(T, TEXT("pickup"), Run.O().ErrandStage(O), EAshfallOrderStage::Pickup);
		T.TestEqualSensitive(TEXT("npc:npc_tamsin"), Run.O().ErrandGuidanceKey(O), FString(TEXT("npc:npc_tamsin")));
		T.TestTrue(TEXT("Tamsin"), Has(Run.O().ErrandObjective(O, Run.Model.Get()), TEXT("Tamsin")));
		T.TestFalse(TEXT("nothing to hand over yet"), Run.O().NoteDelivery(TEXT("npc_ossa"), Run.Pack.Get()));
		T.TestFalse(TEXT("only Tamsin hands it over"), Run.O().NotePickup(TEXT("npc_ossa")));
		T.TestTrue(TEXT("pickup"), Run.O().NotePickup(TEXT("npc_tamsin")));
		T.TestFalse(TEXT("pickup once"), Run.O().NotePickup(TEXT("npc_tamsin")));
		StageIs(T, TEXT("deliver"), Run.O().ErrandStage(O), EAshfallOrderStage::Deliver);
		T.TestEqualSensitive(TEXT("ossa"), Run.O().ErrandGuidanceKey(O), FString(TEXT("ossa")));
		T.TestFalse(TEXT("the crate is not in the pack"), Run.O().NoteDelivery(TEXT("npc_ossa"), Run.Pack.Get()));
		Give(T, Run.P(), { { N(TEXT("field_supply_crate")), 1 } });
		T.TestFalse(TEXT("Brann"), Run.O().NoteDelivery(TEXT("npc_brann"), Run.Pack.Get()));
		T.TestTrue(TEXT("Ossa"), Run.O().NoteDelivery(TEXT("npc_ossa"), Run.Pack.Get()));
		T.TestTrue(TEXT("done"), Run.O().ErrandDone(TEXT("order_med_run")));
		StageIs(T, TEXT("free"), Run.O().ErrandStage(O), EAshfallOrderStage::FreePlay);
		T.TestEqual(TEXT("an errand never moves the main chain"), Run.Advance().Num(), 0);
		FString Why;
		Run.P().Remove(N(TEXT("field_supply_crate")), 1, Why);
		T.TestTrue(TEXT("medkit reward"), O->RewardItems.Num() == 1 && O->RewardItems[0].ItemId == N(TEXT("medkit")));
	}

	void KeepCharge(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("charge"), Run.O().Current(), TEXT("order_keep_charge"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		T.TestTrue(TEXT("cell list: ") + Run.Objective(), Has(Run.Objective(), TEXT("Salvaged Capacitor Cell:\n• Any capacitor 0/2\n• Scrap Alloy 0/2")));
		Give(T, Run.P(), { { N(TEXT("micro_capacitor")), 2 }, { N(TEXT("scrap_alloy")), 2 } });
		Run.RunCraft(T, TEXT("recipe_cell_salvaged_capacitor"));
		T.TestEqual(TEXT("carried is not fitted"), Run.Advance().Num(), 0);
		Run.Fit(TEXT("cell_salvaged_capacitor"));
		T.TestEqual(TEXT("charge done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_keep_charge") }));
	}

	void BoreTrue(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("bore"), Run.O().Current(), TEXT("order_bore_true"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		T.TestTrue(TEXT("barrel list: ") + Run.Objective(), Has(Run.Objective(), TEXT("Bored Alloy Barrel:\n• Refined Alloy Plate 0/1\n• Scrap Alloy 0/2")));
		Give(T, Run.P(), { { N(TEXT("scrap_alloy")), 5 }, { N(TEXT("nanite_residue")), 2 } });
		Run.RunCraft(T, TEXT("recipe_alloy_plate"));
		Run.RunCraft(T, TEXT("recipe_barrel_bored_alloy"));
		Run.Fit(TEXT("barrel_bored_alloy"));
		T.TestEqual(TEXT("bore done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_bore_true") }));
	}

	void Helm(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("helm"), Run.O().Current(), TEXT("order_kit_helmet"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		T.TestTrue(TEXT("the first kit order reveals alloy plate"), Run.M().Knows(TEXT("recipe_alloy_plate")));
		StageIs(T, TEXT("gather"), Run.Stage(), EAshfallOrderStage::Gather);
		T.TestTrue(TEXT("no guidance"), Run.Guidance().IsEmpty());
		T.TestTrue(TEXT("helm list"), Has(Run.Objective(), TEXT("Strap Webbing 0/2")) && Has(Run.Objective(), TEXT("Refined Alloy Plate 0/2")));
		Give(T, Run.P(), { { N(TEXT("scrap_alloy")), 6 }, { N(TEXT("nanite_residue")), 4 }, { N(TEXT("padded_liner")), 1 }, { N(TEXT("strap_webbing")), 2 },
			{ N(TEXT("rivet_stock")), 2 }, { N(TEXT("armoured_shell_casing")), 1 }, { N(TEXT("optic_visor_lens")), 1 } });
		StageIs(T, TEXT("the plate is still to be rolled"), Run.Stage(), EAshfallOrderStage::Gather);
		Run.RunCraft(T, TEXT("recipe_alloy_plate"), 2);
		StageIs(T, TEXT("report"), Run.Stage(), EAshfallOrderStage::Report);
		T.TestEqualSensitive(TEXT("dealer"), Run.Guidance(), FString(TEXT("dealer")));
		T.TestTrue(TEXT("report Brann"), Run.O().NoteReport(TEXT("npc_brann")));
		StageIs(T, TEXT("fabricate"), Run.Stage(), EAshfallOrderStage::Fabricate);
		Run.RunCraft(T, TEXT("recipe_field_helmet"));
		T.TestEqual(TEXT("helm done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_kit_helmet") }));
	}

	void WardenKit(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("arms"), Run.O().Current(), TEXT("order_kit_arms"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		Give(T, Run.P(), { { N(TEXT("scrap_alloy")), 6 }, { N(TEXT("nanite_residue")), 4 }, { N(TEXT("strap_webbing")), 2 }, { N(TEXT("rivet_stock")), 2 } });
		Run.RunCraft(T, TEXT("recipe_alloy_plate"), 2);
		StageIs(T, TEXT("only the helm reports to Brann"), Run.Stage(), EAshfallOrderStage::Fabricate);
		Run.RunCraft(T, TEXT("recipe_field_armguards"));
		T.TestEqual(TEXT("arms done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_kit_arms") }));
		IdIs(T, TEXT("hands"), Run.O().Current(), TEXT("order_kit_hands"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		Give(T, Run.P(), { { N(TEXT("strap_webbing")), 2 }, { N(TEXT("padded_liner")), 1 }, { N(TEXT("rivet_stock")), 1 }, { N(TEXT("copper_filament")), 2 } });
		Run.RunCraft(T, TEXT("recipe_field_gloves"));
		T.TestEqual(TEXT("hands done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_kit_hands") }));
		IdIs(T, TEXT("legs"), Run.O().Current(), TEXT("order_kit_legs"));
		Run.M().OrderStarted(Run.O().Current()->Id);
		Give(T, Run.P(), { { N(TEXT("scrap_alloy")), 9 }, { N(TEXT("nanite_residue")), 6 }, { N(TEXT("padded_liner")), 2 }, { N(TEXT("strap_webbing")), 3 }, { N(TEXT("rivet_stock")), 3 } });
		Run.RunCraft(T, TEXT("recipe_alloy_plate"), 3);
		Run.RunCraft(T, TEXT("recipe_field_leggings"));
		T.TestEqual(TEXT("legs done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_kit_legs") }));
		for (const TCHAR* Piece : { TEXT("field_armguards"), TEXT("field_gloves"), TEXT("field_leggings") }) T.TestEqual(Piece, Run.P().Quantity(N(Piece)), 1);
		for (const TCHAR* Used : { TEXT("alloy_plate"), TEXT("strap_webbing"), TEXT("padded_liner"), TEXT("rivet_stock"), TEXT("scrap_alloy"), TEXT("nanite_residue"), TEXT("copper_filament") })
			T.TestEqual(Used, Run.P().Quantity(N(Used)), 0);
	}

	void RifleAndCarrier(FAutomationTestBase& T, FOrderRun& Run)
	{
		IdIs(T, TEXT("long arm"), Run.O().Current(), TEXT("order_long_arm"));
		StageIs(T, TEXT("hunt"), Run.Stage(), EAshfallOrderStage::Hunt);
		T.TestEqualSensitive(TEXT("warden_rescue"), Run.Guidance(), FString(TEXT("warden_rescue")));
		T.TestTrue(TEXT("distress post"), Has(Run.Objective(), TEXT("outpost distress post")));
		Give(T, Run.P(), { { N(TEXT("field_rifle")), 1 } });
		T.TestEqual(TEXT("long arm done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_long_arm") }));
		T.TestEqual(TEXT("rifle kept"), Run.P().Quantity(N(TEXT("field_rifle"))), 1);
		IdIs(T, TEXT("carrier"), Run.O().Current(), TEXT("order_plate_carrier"));
		StageIs(T, TEXT("hunt"), Run.Stage(), EAshfallOrderStage::Hunt);
		T.TestEqualSensitive(TEXT("caravan"), Run.Guidance(), FString(TEXT("caravan")));
		Run.Collected.Add(N(TEXT("warden_plate_carrier")));
		T.TestEqual(TEXT("carrier done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_plate_carrier") }));
		IdIs(T, TEXT("mark two"), Run.O().Current(), TEXT("order_mark_two"));
	}
}

// ==== FieldOrderTests (all ported) ====================================================================================

ORDERS_TEST(EarlyForemanCompletionPreservesPendingCraftAndPaysOnce)
{
	FOrderRun R;
	const FAshfallFieldOrder* Hunt = R.O().Data().FindOrder(FAshfallFieldOrders::ForemanId);
	FAshfallFieldOrderState S;
	S.Index = 2;
	S.Completed = TArray<FString>({ TEXT("order_steady_hands"), TEXT("order_scavenger_camp") });
	R.O().Restore(&S);
	TestFalse(TEXT("not collected"), R.O().CompleteParallelHunt(Hunt, R.Model.Get(), [](FName) { return false; }));
	TestTrue(TEXT("core"), R.O().CompleteParallelHunt(Hunt, R.Model.Get(), [](FName Id) { return Id == FName(TEXT("foreman_control_core")); }));
	IdIs(*this, TEXT("charge pending"), R.O().Current(), TEXT("order_keep_charge"));
	FAshfallFieldOrderState Saved = R.O().Capture();
	R.O().Restore(&Saved);
	IdIs(*this, TEXT("after restore"), R.O().Current(), TEXT("order_keep_charge"));
	TestFalse(TEXT("pays once"), R.O().CompleteParallelHunt(Hunt, R.Model.Get(), [](FName) { return true; }));
	Saved.Completed.GetValue().Append({ TEXT("order_keep_charge"), TEXT("order_kit_helmet"), TEXT("order_bore_true"), Vest });
	R.O().Restore(&Saved);
	IdIs(*this, TEXT("skips the done foreman"), R.O().Current(), TEXT("order_kit_arms"));
	return true;
}

ORDERS_TEST(OrderDataIsCompleteAndMatchesTheArc)
{
	const FAshfallFieldOrderSet& Set = ShippedOrders();
	TArray<FString> Titles;
	for (const FAshfallFieldOrder& O : Set.Orders) Titles.Add(O.Title);
	TestEqual(TEXT("titles"), Titles, TArray<FString>({ TEXT("Steady Hands"), TEXT("The Scavenger's Camp"), TEXT("Keep the Charge"), TEXT("Warden Kit: Helm"),
		TEXT("Bore It True"), TEXT("Nothing Off the Shelf"), TEXT("The Depot Foreman"), TEXT("Warden Kit: Bracers"), TEXT("Warden Kit: Gloves"),
		TEXT("Warden Kit: Leg Plates"), TEXT("Long Arm"), TEXT("Plate Carrier"), TEXT("Mark II") }));
	TSet<FString> Unique(OrderIds(Set));
	TestEqual(TEXT("13 distinct ids"), Unique.Num(), 13);
	TArray<FString> ErrandIds;
	for (const FAshfallFieldOrder& E : Set.Errands) ErrandIds.Add(E.Id);
	TestEqual(TEXT("errands"), ErrandIds, TArray<FString>({ TEXT("order_med_run"), TEXT("errand_water_run"), TEXT("errand_dock_manifest"), TEXT("errand_karaveen_letter") }));
	for (const FAshfallFieldOrder& E : Set.Errands)
	{
		TestTrue(E.Id + TEXT(" deliver"), E.Goal == EAshfallFieldOrderGoal::Deliver);
		TestNotNull(*(E.Id + TEXT(" after a main order")), Set.FindOrder(E.AvailableAfter));
		TestNotNull(*(E.Id + TEXT(" item")), City().FindItem(E.TargetItemId));
		TestFalse(E.Id + TEXT(" pickup"), E.PickupFrom.IsEmpty());
		TestFalse(E.Id + TEXT(" report"), E.ReportTo.IsEmpty());
		TestNull(TEXT("errand ids never repeat an order's"), Set.FindOrder(E.Id));
	}
	for (const FAshfallFieldOrder& O : Set.Orders)
	{
		TestFalse(O.Id + TEXT(" complete line"), O.CompleteLine.IsEmpty());
		TestFalse(O.Id + TEXT(" brief"), O.Brief.IsEmpty());
		if (O.Goal != EAshfallFieldOrderGoal::CraftFromGroup) TestNotNull(*(O.Id + TEXT(" item")), City().FindItem(O.TargetItemId));
	}
	TestTrue(TEXT("first wants a test fire"), Set.Orders[0].bRequireTestFire);
	TestEqualSensitive(TEXT("foreman encounter"), Set.FindOrder(TEXT("order_depot_foreman"))->ActivateEncounter, FString(TEXT("foreman")));
	const FAshfallFieldOrder& LongArm = *Set.FindOrder(TEXT("order_long_arm"));
	const FAshfallFieldOrder& Carrier = *Set.FindOrder(TEXT("order_plate_carrier"));
	TestTrue(TEXT("long arm collects"), LongArm.Goal == EAshfallFieldOrderGoal::CollectItem);
	TestTrue(TEXT("rifle"), LongArm.TargetItemId == N(TEXT("field_rifle")));
	TestTrue(TEXT("no report"), LongArm.ReportTo.IsEmpty());
	TestTrue(TEXT("no encounter"), LongArm.ActivateEncounter.IsEmpty());
	TestEqualSensitive(TEXT("rescue guidance"), LongArm.Guidance, FString(TEXT("warden_rescue")));
	TestTrue(TEXT("survivors"), Has(LongArm.Brief, TEXT("three surviving Wardens")));
	TestTrue(TEXT("carrier collects"), Carrier.Goal == EAshfallFieldOrderGoal::CollectItem);
	TestTrue(TEXT("carrier item"), Carrier.TargetItemId == N(TEXT("warden_plate_carrier")));
	TestEqualSensitive(TEXT("caravan"), Carrier.ActivateEncounter, FString(TEXT("caravan")));
	auto Guaranteed = [](const TCHAR* Table, const TCHAR* Item)
	{
		const FAshfallLootTable* T = Shipped().FindLootTable(Table);
		return T && T->Entries.ContainsByPredicate([Item](const FAshfallLootEntry& E) { return E.ItemId == FName(Item) && E.bGuaranteeUntilCollected; });
	};
	TestTrue(TEXT("the gunners carry the receiver until one is collected"), Guaranteed(TEXT("loot_feral_gunner"), TEXT("rifle_receiver")));
	TestTrue(TEXT("strongbox carrier"), Guaranteed(TEXT("loot_caravan_strongbox"), TEXT("warden_plate_carrier")));
	TestTrue(TEXT("the rifle is built around the receiver"), Shipped().FindRecipe(TEXT("recipe_field_rifle"))->Inputs.ContainsByPredicate(
		[](const FAshfallCraftIngredient& I) { return I.Id == TEXT("rifle_receiver"); }));
	TestEqual(TEXT("the rifle is earned, not issued"), City().FindItem(N(TEXT("field_rifle")))->StartingQuantity, 0);
	auto RevealedBy = [](const TCHAR* Order, const TCHAR* Output)
	{
		for (const FAshfallCraftRecipe& R : Shipped().Recipes)
		{
			if (R.OutputItemId != FName(Output)) continue;
			for (const FAshfallCraftUnlock& U : R.Unlocks) if (U.Type == TEXT("orderStart") && U.Id == Order) return true;
		}
		return false;
	};
	TestTrue(TEXT("charge reveals the cell"), RevealedBy(TEXT("order_keep_charge"), TEXT("cell_salvaged_capacitor")));
	TestTrue(TEXT("bore reveals the barrel"), RevealedBy(TEXT("order_bore_true"), TEXT("barrel_bored_alloy")));
	return true;
}

ORDERS_TEST(GripOrderWalksGatherFabricateFitTestFireAndCompletesOnce)
{
	FOrderRun Run;
	TestTrue(TEXT("no objective"), Run.Objective().IsEmpty());
	StageIs(*this, TEXT("not started"), Run.Stage(), EAshfallOrderStage::NotStarted);
	TestEqual(TEXT("nothing"), Run.Advance().Num(), 0);
	IdIs(*this, TEXT("begin"), Run.O().Begin(), TEXT("order_steady_hands"));
	TestNull(TEXT("begin once"), Run.O().Begin());
	SteadyHands(*this, Run);
	TestEqual(TEXT("index"), Run.O().Index(), 1);
	IdIs(*this, TEXT("camp next"), Run.O().Current(), TEXT("order_scavenger_camp"));
	return true;
}

ORDERS_TEST(RepeatingAFinishedTaskNeverRestartsOrRepeatsAnOrder)
{
	FOrderRun Run;
	Run.O().Begin();
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	TestTrue(TEXT("fit"), Run.Fit(TEXT("grip_stabilised_pistol")));
	Run.O().NoteShot(Run.Model.Get());
	TestEqual(TEXT("one done"), Run.Advance().Num(), 1);
	FString Why;
	TestTrue(TEXT("remove"), Run.M().TryRemove(TEXT("grip"), Why));
	GiveGripParts(*this, Run.P());
	Run.RunCraft(*this, GripRecipe);
	TestTrue(TEXT("fit again"), Run.Fit(TEXT("grip_stabilised_pistol")));
	TestFalse(TEXT("no second test fire"), Run.O().NoteShot(Run.Model.Get()));
	for (int32 I = 0; I < 3; I++) TestEqual(TEXT("nothing"), Run.Advance().Num(), 0);
	TestEqual(TEXT("index"), Run.O().Index(), 1);
	TestTrue(TEXT("not test fire"), Run.Stage() != EAshfallOrderStage::TestFire);
	return true;
}

ORDERS_TEST(FullArcToFreePlay)
{
	FOrderRun Run;
	Run.O().Begin();
	SteadyHands(*this, Run);
	MedRun(*this, Run);
	IdIs(*this, TEXT("the chain went on regardless"), Run.O().Current(), TEXT("order_scavenger_camp"));
	StageIs(*this, TEXT("camp hunt"), Run.Stage(), EAshfallOrderStage::Hunt);
	TestEqualSensitive(TEXT("camp guidance"), Run.Guidance(), FString(TEXT("scavenger_camp")));
	Run.Collected.Add(N(TEXT("scavenger_notes")));
	TestEqual(TEXT("camp done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_scavenger_camp") }));
	KeepCharge(*this, Run);
	TestEqual(TEXT("water run opens"), Ids(Run.O().OpenErrands()), TArray<FString>({ TEXT("errand_water_run") }));
	Helm(*this, Run);
	BoreTrue(*this, Run);
	ProveVest(*this, Run);
	IdIs(*this, TEXT("foreman"), Run.O().Current(), TEXT("order_depot_foreman"));
	StageIs(*this, TEXT("foreman hunt"), Run.Stage(), EAshfallOrderStage::Hunt);
	TestEqualSensitive(TEXT("foreman guidance"), Run.Guidance(), FString(TEXT("foreman")));
	TestTrue(TEXT("core"), Has(Run.Objective(), TEXT("Foreman Control Core")));
	Run.Collected.Add(N(TEXT("foreman_control_core")));
	TestEqual(TEXT("foreman done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_depot_foreman") }));
	WardenKit(*this, Run);
	RifleAndCarrier(*this, Run);
	StageIs(*this, TEXT("craft"), Run.Stage(), EAshfallOrderStage::Craft);
	TestEqual(TEXT("nothing yet"), Run.Advance().Num(), 0);
	Give(*this, Run.P(), { { N(TEXT("actuator_intact")), 1 }, { N(TEXT("alloy_plate")), 2 } });
	Run.RunCraft(*this, TEXT("recipe_grip_gyro_braced"));
	TestEqual(TEXT("mark two done"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_mark_two") }));
	TestTrue(TEXT("free play"), Run.O().FreePlay());
	TestNull(TEXT("no current"), Run.O().Current());
	TestEqualSensitive(TEXT("free objective"), Run.Objective(), ShippedOrders().FreePlayObjective);
	TestEqual(TEXT("nothing more"), Run.Advance().Num(), 0);
	return true;
}

ORDERS_TEST(AlreadyMetOrdersCompleteTogetherInOrder)
{
	FOrderRun Run;
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 }, { N(TEXT("cell_salvaged_capacitor")), 1 }, { N(TEXT("barrel_bored_alloy")), 1 } });
	for (const TCHAR* Mod : { TEXT("grip_stabilised_pistol"), TEXT("cell_salvaged_capacitor"), TEXT("barrel_bored_alloy") }) Run.Fit(Mod);
	Give(*this, Run.P(), { { N(TEXT("alloy_plate")), 7 }, { N(TEXT("padded_liner")), 4 }, { N(TEXT("strap_webbing")), 9 }, { N(TEXT("rivet_stock")), 8 },
		{ N(TEXT("copper_filament")), 2 }, { N(TEXT("armoured_shell_casing")), 1 }, { N(TEXT("optic_visor_lens")), 1 } });
	for (const TCHAR* Piece : { TEXT("recipe_field_helmet"), TEXT("recipe_field_armguards"), TEXT("recipe_field_gloves"), TEXT("recipe_field_leggings") }) Run.RunCraft(*this, Piece);
	Run.O().Begin();
	TestEqual(TEXT("order 1 still wants its test fire"), Run.Advance().Num(), 0);
	Run.O().NoteShot(Run.Model.Get());
	TestEqual(TEXT("the camp is never already met"), Ids(Run.Advance()), TArray<FString>({ TEXT("order_steady_hands") }));
	Run.Collected.Add(N(TEXT("scavenger_notes")));
	TestEqual(TEXT("the vest still wants its proof"), Ids(Run.Advance()),
		TArray<FString>({ TEXT("order_scavenger_camp"), TEXT("order_keep_charge"), TEXT("order_kit_helmet"), TEXT("order_bore_true") }));
	ProveVest(*this, Run);
	IdIs(*this, TEXT("foreman"), Run.O().Current(), TEXT("order_depot_foreman"));
	Run.Collected.Add(N(TEXT("foreman_control_core")));
	TestEqual(TEXT("kit follows"), Ids(Run.Advance()),
		TArray<FString>({ TEXT("order_depot_foreman"), TEXT("order_kit_arms"), TEXT("order_kit_hands"), TEXT("order_kit_legs") }));
	IdIs(*this, TEXT("long arm"), Run.O().Current(), TEXT("order_long_arm"));
	return true;
}

ORDERS_TEST(ProgressRoundTripsAndClampsCorruptIndices)
{
	FOrderRun Run;
	Run.O().Begin();
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	Run.Fit(TEXT("grip_stabilised_pistol"));
	Run.O().NoteShot(Run.Model.Get());
	Run.Advance();
	Run.O().OpenErrands();
	TestTrue(TEXT("pickup"), Run.O().NotePickup(TEXT("npc_tamsin")));
	FAshfallFieldOrderProgress Copy(Orders());
	const FAshfallFieldOrderState Back = RoundTrip(*this, Run.O().Capture());
	Copy.Restore(&Back);
	TestEqual(TEXT("index"), Copy.Index(), 1);
	TestTrue(TEXT("test fired"), Copy.TestFired(TEXT("order_steady_hands")));
	TestTrue(TEXT("the errand's pickup is saved"), Copy.PickedUp(TEXT("order_med_run")));
	TestFalse(TEXT("not delivered"), Copy.Delivered(TEXT("order_med_run")));
	TestTrue(TEXT("open"), Copy.ErrandOpen(TEXT("order_med_run")));
	StageIs(*this, TEXT("deliver"), Copy.ErrandStage(Copy.Errand(TEXT("order_med_run"))), EAshfallOrderStage::Deliver);
	TestEqualSensitive(TEXT("capture id"), Run.O().Capture().Id, FString(TEXT("order_scavenger_camp")));
	auto OldSave = [&](int32 Index, const TCHAR* Id, TFunction<bool(FName)> Owns = nullptr)
	{
		FAshfallFieldOrderState S;
		S.Index = Index;
		S.Id = Id ? Id : TEXT("");
		Copy.Restore(&S, Owns);
	};
	// An older save (no completed list) is done up to its place, less the order introduced since (the vest)
	OldSave(1, TEXT("order_long_arm"));
	IdIs(*this, TEXT("vest first"), Copy.Current(), Vest);
	TestTrue(TEXT("legs done"), Copy.Completed(TEXT("order_kit_legs")));
	TestTrue(TEXT("foreman done"), Copy.Completed(TEXT("order_depot_foreman")));
	TestFalse(TEXT("long arm open"), Copy.Completed(TEXT("order_long_arm")));
	OldSave(2, TEXT("order_retired"));
	IdIs(*this, TEXT("old index"), Copy.Current(), TEXT("order_keep_charge"));
	TestTrue(TEXT("camp done"), Copy.Completed(TEXT("order_scavenger_camp")));
	TestFalse(TEXT("an unknown id falls back to the old index"), Copy.Completed(TEXT("order_keep_charge")));
	OldSave(3, FAshfallFieldOrderState::FreePlayId);
	IdIs(*this, TEXT("free play plays the vest"), Copy.Current(), Vest);
	OldSave(3, FAshfallFieldOrderState::FreePlayId, [](FName) { return true; });
	TestTrue(TEXT("introduced orders whose items are owned complete"), Copy.FreePlay());
	const FAshfallFieldOrderState Older = Parse(*this, TEXT("{\"index\":1,\"testFired\":[]}"));
	Copy.Restore(&Older);
	IdIs(*this, TEXT("older saves keep their place"), Copy.Current(), TEXT("order_scavenger_camp"));
	OldSave(99, nullptr, [](FName) { return true; });
	TestTrue(TEXT("free"), Copy.FreePlay());
	TestEqual(TEXT("clamped"), Copy.Index(), ShippedOrders().Orders.Num());
	OldSave(-7, nullptr);
	TestFalse(TEXT("not started"), Copy.Started());
	Copy.Restore(nullptr);
	TestEqual(TEXT("null"), Copy.Index(), -1);
	return true;
}

ORDERS_TEST(ObjectiveTemplatesAreDataNotCode)
{
	TSharedRef<FAshfallFieldOrderSet> Set = Orders();
	Set->GatherFormat = TEXT("GATHER[{brief}|{recipe}|{inputs}]");
	Set->InputFormat = TEXT("{need}x{name}");
	Set->InputSeparator = TEXT("+");
	FOrderRun Run(Set);
	Run.O().Begin();
	Run.O().NoteReport(TEXT("npc_brann"));
	const FString Expected = TEXT("GATHER[") + FAshfallFieldOrderProgress::NotesLine(FAshfallFieldOrderProgress::Fill(Set->Orders[0].Brief, { { TEXT("item"), TEXT("Stabilised Pistol Grip") } }))
		+ TEXT("|Stabilised Pistol Grip|1xScavenger's Broken Pistol+1xAny servo+2xScrap Alloy+2xAny tier-one nanites]");
	TestEqualSensitive(TEXT("objective"), Run.Objective(), Expected);
	return true;
}

// ==== OpeningPacingTests. Not ported here: EveryDialogueConditionParsesAndNamesARealNode (dialogue data, not orders),
// FieldFindsSupplyTheTripAndTheBootsFitANewColonist (loot and character), PackDropRules (pack drop, not ported). ========

ORDERS_TEST(ErrandConditionsReadTheErrandStage)
{
	FTestQuestState S;
	TestFalse(TEXT("not open"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run"), &S));
	S.Errands.Add(TEXT("order_med_run"), EAshfallOrderStage::Pickup);
	TestTrue(TEXT("open"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run"), &S));
	TestTrue(TEXT("pickup"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run:Pickup"), &S));
	TestFalse(TEXT("deliver"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run:deliver"), &S));
	S.Errands.Add(TEXT("order_med_run"), EAshfallOrderStage::FreePlay);
	TestFalse(TEXT("done is no longer active"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run"), &S));
	TestTrue(TEXT("done"), FAshfallQuestConditions::Evaluate(TEXT("errand:order_med_run:Done"), &S));
	TestEqual(TEXT("parses"), FAshfallQuestConditions::Problems(TEXT("errand:x, !errand:y:Pickup")).Num(), 0);
	TestTrue(TEXT("bare errand"), FAshfallQuestConditions::Problems(TEXT("errand")).Num() > 0);
	return true;
}

ORDERS_TEST(ResidentsGiveAndReceiveTheirErrands)
{
	for (const FAshfallFieldOrder& E : ShippedOrders().Errands)
	{
		const FAshfallNpcDefinition Giver = Npc(E.PickupFrom);
		const FAshfallNpcDefinition Receiver = Npc(E.ReportTo);
		FTestQuestState S;
		S.Errands.Add(E.Id, EAshfallOrderStage::Pickup);
		TestNotEqual(E.Id + TEXT(": the giver opens with the errand"), FAshfallDialogueFlow::StartNode(Giver, &S), FString(TEXT("greeting")));
		S.Errands.Add(E.Id, EAshfallOrderStage::Deliver);
		S.ItemSet.Add(E.TargetItemId.ToString());
		TestNotEqual(E.Id + TEXT(": the receiver opens with the hand-over"), FAshfallDialogueFlow::StartNode(Receiver, &S), FString(TEXT("greeting")));
		S.Errands.Add(E.Id, EAshfallOrderStage::FreePlay);
		S.ItemSet.Reset();
		FTestQuestState Fresh;
		TestNotEqual(TEXT("no crash after it is done"), FAshfallDialogueFlow::StartNode(Giver, &S), FAshfallDialogueFlow::StartNode(Giver, &Fresh) + TEXT("x"));
	}
	for (const TCHAR* Id : { TEXT("npc_nadje"), TEXT("npc_pell"), TEXT("npc_oren") }) TestNotNull(Id, Npc(Id).FindNode(TEXT("greeting")));
	return true;
}

ORDERS_TEST(ErrandsRunAlongsideTheChainAndRoundTrip)
{
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	FAshfallFieldOrderProgress P(Orders());
	TestEqual(TEXT("nothing before the primer"), P.OpenErrands().Num(), 0);
	P.Begin();
	TestEqual(TEXT("Med Run waits for Steady Hands"), P.OpenErrands().Num(), 0);
	FAshfallFieldOrderState S = P.Capture();
	S.Completed = TArray<FString>({ TEXT("order_steady_hands"), TEXT("order_scavenger_camp"), TEXT("order_keep_charge") });
	P.Restore(&S);
	TestTrue(TEXT("two open"), SameSet(Ids(P.OpenErrands()), { TEXT("order_med_run"), TEXT("errand_water_run") }));
	TestEqual(TEXT("two at once"), P.ActiveErrands().Num(), 2);
	TestTrue(TEXT("oren"), P.NotePickup(TEXT("npc_oren")));
	Give(*this, *Pack, { { N(TEXT("ration_water_can")), 2 } });
	TestTrue(TEXT("pell"), P.NoteDelivery(TEXT("npc_pell"), Pack.Get()));
	TestTrue(TEXT("water done"), P.ErrandDone(TEXT("errand_water_run")));
	StageIs(*this, TEXT("the other errand is untouched"), P.ErrandStage(P.Errand(TEXT("order_med_run"))), EAshfallOrderStage::Pickup);
	FAshfallFieldOrderProgress Copy(Orders());
	const FAshfallFieldOrderState Back = RoundTrip(*this, P.Capture());
	Copy.Restore(&Back);
	TestTrue(TEXT("done kept"), Copy.ErrandDone(TEXT("errand_water_run")));
	TestTrue(TEXT("open kept"), Copy.ErrandOpen(TEXT("order_med_run")));
	TestEqual(TEXT("no line again after a load"), Copy.OpenErrands().Num(), 0);
	TestEqualSensitive(TEXT("tamsin"), Copy.ErrandGuidanceKey(Copy.Errand(TEXT("order_med_run"))), FString(TEXT("npc:npc_tamsin")));
	return true;
}

ORDERS_TEST(TheCampOrderFollowsSteadyHandsAndItsLootFeedsTheCell)
{
	const FAshfallFieldOrder& Camp = ShippedOrders().Orders[1];
	TestEqualSensitive(TEXT("camp second"), Camp.Id, FString(TEXT("order_scavenger_camp")));
	TestTrue(TEXT("collect"), Camp.Goal == EAshfallFieldOrderGoal::CollectItem);
	TestEqualSensitive(TEXT("guidance"), Camp.Guidance, FString(TEXT("scavenger_camp")));
	const FAshfallLootTable* Table = Shipped().FindLootTable(TEXT("loot_scavenger_camp"));
	if (!TestNotNull(TEXT("table"), Table)) return false;
	const FAshfallLootEntry* Notes = Table->Entries.FindByPredicate([](const FAshfallLootEntry& E) { return E.ItemId == FName(TEXT("scavenger_notes")); });
	TestTrue(TEXT("notes guaranteed"), Notes && Notes->bGuaranteeUntilCollected);
	const FAshfallLootEntry* Caps = Table->Entries.FindByPredicate([](const FAshfallLootEntry& E) { return E.ItemId == FName(TEXT("micro_capacitor")); });
	if (!TestNotNull(TEXT("caps"), Caps)) return false;
	TestEqual(TEXT("two caps"), Caps->MinQuantity, 2);
	TestEqual(TEXT("always"), Caps->Chance, 1.f);
	const FAshfallCraftIngredient* CapIn = Shipped().FindRecipe(TEXT("recipe_cell_salvaged_capacitor"))->Inputs.FindByPredicate(
		[](const FAshfallCraftIngredient& I) { return I.Id == TEXT("component:capacitor"); });
	TestTrue(TEXT("the camp alone covers the cell's capacitors"), CapIn && CapIn->Quantity <= Caps->MinQuantity);
	TestTrue(TEXT("notes not traded"), City().FindItem(N(TEXT("scavenger_notes")))->bExcludeFromTrade);
	return true;
}

ORDERS_TEST(SteadyHandsNoLongerAsksOssaToIdentifyTheServo)
{
	TestTrue(TEXT("no identifyBy"), City().FindItem(N(TEXT("droid_servo_damaged")))->IdentifyBy.IsEmpty());
	const FAshfallCraftRecipe& Grip = *Shipped().FindRecipe(GripRecipe);
	TestTrue(TEXT("unlock"), Grip.Unlocks.Num() == 1 && Grip.Unlocks[0].Type == TEXT("orderStart") && Grip.Unlocks[0].Id == TEXT("order_steady_hands"));
	TestTrue(TEXT("pistol input"), Grip.Inputs.ContainsByPredicate([](const FAshfallCraftIngredient& I) { return I.Id == TEXT("scavenger_pistol_broken"); }));
	const FAshfallFieldOrder& Steady = ShippedOrders().Orders[0];
	TestTrue(TEXT("report first"), Steady.bReportFirst);
	TestTrue(TEXT("start item"), Steady.StartItems.Num() == 1 && Steady.StartItems[0].ItemId == N(TEXT("scavenger_pistol_broken")));
	return true;
}

// ==== ArmourVestOrderTests. Not ported: WornQualityPicksTheLook (PlayerArmourVisuals materials, presentation). ==========

namespace AshfallOrdersTests
{
	/** ArmourVestOrderTests Run: no character, the timer route, every order before the vest done. */
	struct FVestRun : FOrderRun
	{
		FVestRun() : FOrderRun(Orders(), Data(), nullptr, false) {}
		void PastSteadyHands(FAutomationTestBase& T)
		{
			O().Begin();
			FAshfallFieldOrderState S = O().Capture();
			TArray<FString> Before;
			for (const FAshfallFieldOrder& Order : O().Data().Orders)
			{
				if (Order.Id == Vest) break;
				Before.Add(Order.Id);
			}
			S.Completed = Before;
			O().Restore(&S);
			IdIs(T, TEXT("vest current"), O().Current(), Vest);
		}
	};

	TUniquePtr<FAshfallFieldOrderProgress> Old(FAutomationTestBase& T, const TCHAR* Json, TFunction<bool(FName)> Owns = nullptr)
	{
		TUniquePtr<FAshfallFieldOrderProgress> P = MakeUnique<FAshfallFieldOrderProgress>(Orders());
		const FAshfallFieldOrderState S = Parse(T, Json);
		P->Restore(&S, Owns);
		return P;
	}
}

ORDERS_TEST(TheVestOrderIsDataAndFollowsSteadyHands)
{
	const FAshfallFieldOrderSet& Set = ShippedOrders();
	const TArray<FString> Ids = OrderIds(Set);
	TestEqual(TEXT("after the helm and the barrel"), Ids.IndexOfByKey(FString(Vest)), Ids.IndexOfByKey(FString(TEXT("order_bore_true"))) + 1);
	const FAshfallFieldOrder& O = *Set.FindOrder(Vest);
	TestTrue(TEXT("prove"), O.Goal == EAshfallFieldOrderGoal::ProveItem);
	TestTrue(TEXT("vest"), O.TargetItemId == N(TEXT("field_vest")));
	TestEqualSensitive(TEXT("torr"), O.ReportTo, FString(TEXT("npc_torr")));
	TestEqualSensitive(TEXT("repair"), O.RepairRecipeId, FString(TEXT("recipe_field_vest_service")));
	TestEqual(TEXT("hits"), O.ProofHits, 3);
	TestEqualSensitive(TEXT("flag"), O.ProofFlag, FString(TEXT("vest_proved")));
	TestTrue(TEXT("introduced"), Set.Introduced.Contains(Vest));
	TestEqualSensitive(TEXT("armoury guidance"), Set.GuidanceFor(TEXT("station_armour_bench")), FString(TEXT("armoury_bench")));
	const FAshfallCraftRecipe& VestRecipe = *Shipped().FindRecipe(TEXT("recipe_field_vest"));
	TestEqualSensitive(TEXT("station"), VestRecipe.StationId, FString(TEXT("station_armour_bench")));
	TestEqualSensitive(TEXT("assembly"), VestRecipe.Assembly, FString(TEXT("assembly_field_vest")));
	TestTrue(TEXT("unlock"), VestRecipe.Unlocks.Num() == 1 && VestRecipe.Unlocks[0].Type == TEXT("orderStart") && VestRecipe.Unlocks[0].Id == Vest);
	TArray<FString> Inputs;
	for (const FAshfallCraftIngredient& I : VestRecipe.Inputs) Inputs.Add(I.Id);
	TestTrue(TEXT("inputs"), SameSet(Inputs, { TEXT("salvaged_chest_plate"), TEXT("chest_rig_harness"), TEXT("alloy_plate"), TEXT("strap_webbing"), TEXT("rivet_stock") }));
	const FAshfallCraftRecipe& Fix = *Shipped().FindRecipe(TEXT("recipe_field_vest_service"));
	TestEqualSensitive(TEXT("fix station"), Fix.StationId, FString(TEXT("station_armour_bench")));
	TestEqualSensitive(TEXT("fix assembly"), Fix.Assembly, FString(TEXT("assembly_field_vest_service")));
	TArray<FString> FixInputs;
	for (const FAshfallCraftIngredient& I : Fix.Inputs) FixInputs.Add(FString::Printf(TEXT("%sx%d"), *I.Id, I.Quantity));
	TestTrue(TEXT("fix inputs"), SameSet(FixInputs, { TEXT("alloy_platex1"), TEXT("rivet_stockx2") }));
	TestTrue(TEXT("the cracked plate comes off as scrap"), Fix.OutputItemId == N(TEXT("scrap_alloy")));
	const FAshfallItemSpec* Plate = City().FindItem(N(TEXT("torr_holed_plate")));
	TestTrue(TEXT("holed plate"), Plate && Plate->bExcludeFromTrade && Plate->WeightKg == 0.f);
	return true;
}

ORDERS_TEST(TheVestWalksGatherReportBenchProve)
{
	FVestRun Run;
	Run.PastSteadyHands(*this);
	Run.M().OrderStarted(Vest);
	StageIs(*this, TEXT("gather"), Run.Stage(), EAshfallOrderStage::Gather);
	Give(*this, Run.P(), { { N(TEXT("salvaged_chest_plate")), 3 }, { N(TEXT("chest_rig_harness")), 2 }, { N(TEXT("alloy_plate")), 2 }, { N(TEXT("strap_webbing")), 4 }, { N(TEXT("rivet_stock")), 4 } });
	StageIs(*this, TEXT("report"), Run.Stage(), EAshfallOrderStage::Report);
	TestEqualSensitive(TEXT("armoury"), Run.Guidance(), FString(TEXT("armoury_bench")));
	TestFalse(TEXT("not Brann"), Run.O().NoteReport(TEXT("npc_brann")));
	TestTrue(TEXT("Torr"), Run.O().NoteReport(TEXT("npc_torr")));
	StageIs(*this, TEXT("fabricate"), Run.Stage(), EAshfallOrderStage::Fabricate);
	TestEqualSensitive(TEXT("armoury"), Run.Guidance(), FString(TEXT("armoury_bench")));
	FString Why;
	TestTrue(*Why, Run.M().TryCraft(TEXT("recipe_field_vest"), TEXT("station_armour_bench"), Why));
	StageIs(*this, TEXT("prove"), Run.Stage(), EAshfallOrderStage::Prove);
	TestTrue(TEXT("no guidance"), Run.Guidance().IsEmpty());
	TestTrue(TEXT("proof text: ") + Run.Objective(), Has(Run.Objective(), TEXT("proof post")) && Has(Run.Objective(), TEXT("3 shots")));
	TestEqual(TEXT("made is not proved"), Run.O().Advance(Run.Model.Get(), [](FName) { return false; }).Num(), 0);
	return true;
}

ORDERS_TEST(AStandardVestPassesOnTheThirdHit)
{
	FVestRun Run;
	Run.PastSteadyHands(*this);
	Give(*this, Run.P(), { { N(TEXT("field_vest")), 1 } });
	auto Hit = [&Run]() { return Run.O().NoteProofHit(Run.Model.Get(), Run.Pack.Get(), EAshfallCraftQuality::Standard); };
	TestTrue(TEXT("1"), Hit() == EAshfallProofVerdict::Counting);
	TestTrue(TEXT("2"), Hit() == EAshfallProofVerdict::Counting);
	TestTrue(TEXT("1 shots left"), Has(Run.Objective(), TEXT("1 shots")));
	TestTrue(TEXT("pass"), Hit() == EAshfallProofVerdict::Pass);
	TestEqual(TEXT("vest done"), Ids(Run.O().Advance(Run.Model.Get(), [](FName) { return false; })), TArray<FString>({ Vest }));
	TestTrue(TEXT("never twice"), Hit() == EAshfallProofVerdict::None);
	IdIs(*this, TEXT("foreman next"), Run.O().Current(), TEXT("order_depot_foreman"));
	return true;
}

ORDERS_TEST(ARoughVestCracksIsRepairedAndThenPasses)
{
	FVestRun Run;
	Run.PastSteadyHands(*this);
	Run.M().OrderStarted(Vest);
	Give(*this, Run.P(), { { N(TEXT("field_vest")), 1 } });
	auto Hit = [&Run]() { return Run.O().NoteProofHit(Run.Model.Get(), Run.Pack.Get(), EAshfallCraftQuality::Rough); };
	TestTrue(TEXT("1"), Hit() == EAshfallProofVerdict::Counting);
	TestTrue(TEXT("crack"), Hit() == EAshfallProofVerdict::Crack);
	StageIs(*this, TEXT("repair"), Run.Stage(), EAshfallOrderStage::Repair);
	TestEqualSensitive(TEXT("armoury"), Run.Guidance(), FString(TEXT("armoury_bench")));
	const FAshfallCraftRecipe* Bench = Run.O().BenchRecipe(Run.Model.Get(), Run.Pack.Get());
	TestTrue(TEXT("service job"), Bench && Bench->Id == TEXT("recipe_field_vest_service"));
	TestTrue(TEXT("no proof while cracked"), Hit() == EAshfallProofVerdict::None);
	Give(*this, Run.P(), { { N(TEXT("alloy_plate")), 1 }, { N(TEXT("rivet_stock")), 2 } });
	FString Why;
	TestTrue(*Why, Run.M().TryCraft(TEXT("recipe_field_vest_service"), TEXT("station_armour_bench"), Why));
	StageIs(*this, TEXT("prove again"), Run.Stage(), EAshfallOrderStage::Prove);
	for (int32 I = 0; I < 2; I++) TestTrue(TEXT("a repaired Rough vest does not crack again"), Hit() == EAshfallProofVerdict::Counting);
	TestTrue(TEXT("pass"), Hit() == EAshfallProofVerdict::Pass);
	FAshfallFieldOrderProgress Copy(Orders());
	const FAshfallFieldOrderState Back = RoundTrip(*this, Run.O().Capture());
	Copy.Restore(&Back);
	TestTrue(TEXT("proved saved"), Copy.Proved(Vest));
	TestTrue(TEXT("cracked saved"), Copy.Cracked(Vest));
	return true;
}

ORDERS_TEST(ProofRulesAreFixed)
{
	TestTrue(TEXT("rough cracks"), FAshfallProofRules::Verdict(2, EAshfallCraftQuality::Rough, false) == EAshfallProofVerdict::Crack);
	TestTrue(TEXT("fine counts"), FAshfallProofRules::Verdict(2, EAshfallCraftQuality::Fine, false) == EAshfallProofVerdict::Counting);
	TestTrue(TEXT("fine passes"), FAshfallProofRules::Verdict(3, EAshfallCraftQuality::Fine, false) == EAshfallProofVerdict::Pass);
	TestTrue(TEXT("repaired rough passes"), FAshfallProofRules::Verdict(3, EAshfallCraftQuality::Rough, true) == EAshfallProofVerdict::Pass);
	TestTrue(TEXT("no hits"), FAshfallProofRules::Verdict(0, EAshfallCraftQuality::Rough, false) == EAshfallProofVerdict::None);
	return true;
}

ORDERS_TEST(AnOlderSaveKeepsItsPlaceAndPlaysTheVestFirst)
{
	// the four C# TestCases in one test
	const TArray<FString> Ids = OrderIds(ShippedOrders());
	for (const TCHAR* SavedOn : { TEXT("order_steady_hands"), TEXT("order_kit_helmet"), TEXT("order_keep_charge"), TEXT("order_long_arm") })
	{
		const FString Json = FString::Printf(TEXT("{\"index\":1,\"id\":\"%s\",\"testFired\":[\"order_steady_hands\"]}"), SavedOn);
		TUniquePtr<FAshfallFieldOrderProgress> P = Old(*this, *Json);
		const int32 At = Ids.IndexOfByKey(FString(SavedOn));
		for (int32 I = 0; I < Ids.Num(); I++)
		{
			const bool bBefore = I < At && Ids[I] != Vest;
			TestEqual(Ids[I] + TEXT(" (saved on ") + SavedOn + TEXT(")"), P->Completed(Ids[I]), bBefore);
		}
		IdIs(*this, SavedOn, P->Current(), Ids.IndexOfByKey(FString(Vest)) < At ? Vest : SavedOn);
		TestTrue(TEXT("test fired kept"), P->TestFired(TEXT("order_steady_hands")));
	}
	return true;
}

ORDERS_TEST(NoOrderIsSkippedOrPaidTwiceAfterAMigration)
{
	TUniquePtr<FAshfallFieldOrderProgress> P = Old(*this, TEXT("{\"index\":5,\"id\":\"order_long_arm\",\"testFired\":[\"order_steady_hands\"]}"));
	FVestRun Run;
	Give(*this, Run.P(), { { N(TEXT("field_vest")), 1 } });
	for (int32 I = 0; I < 3; I++) P->NoteProofHit(Run.Model.Get(), Run.Pack.Get(), EAshfallCraftQuality::Standard);
	TestEqual(TEXT("only the vest pays"), Ids(P->Advance(Run.Model.Get(), [](FName) { return false; })), TArray<FString>({ Vest }));
	IdIs(*this, TEXT("back where the save was"), P->Current(), TEXT("order_long_arm"));
	TestEqual(TEXT("nothing more"), P->Advance(Run.Model.Get(), [](FName) { return false; }).Num(), 0);
	return true;
}

ORDERS_TEST(ABoughtVestCompletesTheNewOrderWithNoReward)
{
	TUniquePtr<FAshfallFieldOrderProgress> P = Old(*this, TEXT("{\"index\":2,\"id\":\"order_kit_arms\",\"testFired\":[]}"),
		[](FName Id) { return Id == FName(TEXT("field_vest")); });
	TestTrue(TEXT("vest done"), P->Completed(Vest));
	TestTrue(TEXT("migrated"), P->MigratedIntroduced().Contains(Vest));
	IdIs(*this, TEXT("arms"), P->Current(), TEXT("order_kit_arms"));
	FOrderRun Run(Orders(), Data(), nullptr, false, false);
	TestEqual(TEXT("nothing completes through Advance, so no reward is paid"), P->Advance(Run.Model.Get(), [](FName) { return false; }).Num(), 0);
	return true;
}

ORDERS_TEST(FreePlayAndNoIdSavesMigrate)
{
	TUniquePtr<FAshfallFieldOrderProgress> Free = Old(*this, TEXT("{\"index\":11,\"id\":\"#freeplay\",\"testFired\":[]}"));
	IdIs(*this, TEXT("vest"), Free->Current(), Vest);
	for (const FString& Id : OrderIds(ShippedOrders())) if (Id != Vest) TestTrue(Id, Free->Completed(Id));
	TUniquePtr<FAshfallFieldOrderProgress> Owned = Old(*this, TEXT("{\"index\":11,\"id\":\"#freeplay\",\"testFired\":[]}"), [](FName) { return true; });
	TestTrue(TEXT("owned free"), Owned->FreePlay());
	TUniquePtr<FAshfallFieldOrderProgress> NoId = Old(*this, TEXT("{\"index\":3,\"testFired\":[]}"));
	for (const TCHAR* Id : { TEXT("order_steady_hands"), TEXT("order_scavenger_camp"), TEXT("order_keep_charge") }) TestTrue(Id, NoId->Completed(Id));
	TestFalse(TEXT("helm open"), NoId->Completed(TEXT("order_kit_helmet")));
	IdIs(*this, TEXT("helm next"), NoId->Current(), TEXT("order_kit_helmet"));
	TUniquePtr<FAshfallFieldOrderProgress> NotStarted = Old(*this, TEXT("{\"index\":-1,\"testFired\":[]}"));
	TestFalse(TEXT("not started"), NotStarted->Started());
	return true;
}

ORDERS_TEST(ANewSaveRoundTripsByRecord)
{
	FVestRun Run;
	Run.PastSteadyHands(*this);
	const FString Json = Run.O().Capture().ToJsonString();
	TestTrue(TEXT("completed written"), Has(Json, TEXT("completed")));
	FAshfallFieldOrderProgress Copy(Orders());
	FAshfallFieldOrderState S;
	FString Error;
	TestTrue(*Error, FAshfallFieldOrderState::FromJsonString(Json, S, Error));
	Copy.Restore(&S);
	IdIs(*this, TEXT("vest"), Copy.Current(), Vest);
	TestTrue(TEXT("steady done"), Copy.Completed(TEXT("order_steady_hands")));
	TestFalse(TEXT("foreman open"), Copy.Completed(TEXT("order_depot_foreman")));
	return true;
}

ORDERS_TEST(TheProofReadsTheMadeQuality)
{
	FVestRun Run;
	TestTrue(TEXT("model"), FAshfallFieldOrders::QualityOf(Run.Model.Get(), nullptr, N(TEXT("field_vest")), TEXT("armour_chest")) == EAshfallCraftQuality::Standard);
	TestTrue(TEXT("nothing"), FAshfallFieldOrders::QualityOf(nullptr, nullptr, N(TEXT("field_vest")), TEXT("armour_chest")) == EAshfallCraftQuality::Standard);
	return true;
}

ORDERS_TEST(DialogueIsGatedOnTheVestOrder)
{
	const FAshfallNpcDefinition Torr = Npc(TEXT("npc_torr"));
	for (const TCHAR* Node : { TEXT("torr_first"), TEXT("torr_why"), TEXT("torr_why_not_sell"), TEXT("torr_brief"), TEXT("torr_missing"), TEXT("torr_ready"),
		TEXT("proof_send"), TEXT("proof_repair"), TEXT("torr_proved") })
	{
		TestNotNull(Node, Torr.FindNode(Node));
	}
	const FAshfallDialogueNode* Ready = Torr.FindNode(TEXT("torr_ready"));
	TestTrue(TEXT("ready opens the bench"), Ready && Ready->Choices.ContainsByPredicate([](const FAshfallDialogueChoice& C) { return C.Action == TEXT("fabricator"); }));
	for (const FAshfallDialogueEntry& E : Torr.Entries) TestEqual(E.Node, FAshfallQuestConditions::Problems(E.Requires).Num(), 0);
	for (const TPair<const TCHAR*, const TCHAR*>& Pair : { TPair<const TCHAR*, const TCHAR*>(TEXT("npc_mira"), TEXT("mira_no_armour")),
		TPair<const TCHAR*, const TCHAR*>(TEXT("npc_brann"), TEXT("brann_redirect")) })
	{
		const FAshfallNpcDefinition D = Npc(Pair.Key);
		const FAshfallDialogueEntry* E = D.Entries.FindByPredicate([&Pair](const FAshfallDialogueEntry& X) { return X.Node == Pair.Value; });
		if (!TestNotNull(Pair.Key, E)) continue;
		TestTrue(FString(Pair.Key) + TEXT(" gated"), Has(E->Requires, *(FString(TEXT("order:")) + Vest)));
		TestEqual(Pair.Key, FAshfallQuestConditions::Problems(E->Requires).Num(), 0);
		TestNotNull(Pair.Value, D.FindNode(Pair.Value));
	}
	return true;
}

// ==== SalvageShopTests: the order half of ReportVisitsRoundTripThroughSavesAndOldSavesAskForTheVisit. The other tests are
// dialogue, HUD and scene (ported elsewhere or not at all). ============================================================

ORDERS_TEST(ReportVisitsRoundTripThroughSavesAndOldSavesAskForTheVisit)
{
	const FAshfallFieldOrderSet& Set = ShippedOrders();
	FAshfallFieldOrderProgress A(Orders());
	A.Begin();
	TestTrue(TEXT("report"), A.NoteReport(TEXT("npc_brann")));
	FAshfallFieldOrderProgress B(Orders());
	const FAshfallFieldOrderState Back = RoundTrip(*this, A.Capture());
	B.Restore(&Back);
	TestTrue(TEXT("current reported"), B.CurrentReported());
	TestTrue(TEXT("reported"), B.Reported(TEXT("order_steady_hands")));
	FAshfallFieldOrderProgress OldSave(Orders());
	const FAshfallFieldOrderState S = Parse(*this, TEXT("{\"index\":0,\"testFired\":[]}"));
	OldSave.Restore(&S);
	TestFalse(TEXT("old saves ask for the visit"), OldSave.CurrentReported());
	TArray<FString> Reporting;
	for (const FAshfallFieldOrder& O : Set.Orders) if (!O.ReportTo.IsEmpty()) Reporting.Add(O.Id);
	TestEqual(TEXT("the grip, Warden helm and vest retain their visits"), Reporting, TArray<FString>({ TEXT("order_steady_hands"), TEXT("order_kit_helmet"), Vest }));
	TestEqualSensitive(TEXT("brann"), Set.Orders[0].ReportTo, FString(TEXT("npc_brann")));
	TestEqualSensitive(TEXT("dealer"), Set.Orders[0].ReportGuidance, FString(TEXT("dealer")));
	TestTrue(TEXT("fabricate names Brann"), Has(Set.FabricateFormat, TEXT("Brann")));
	TestTrue(TEXT("fit names Brann"), Has(Set.FitFormat, TEXT("Brann")));
	for (const FAshfallFieldOrder& O : Set.Orders)
	{
		for (const FString* Line : { &O.StartLine, &O.CompleteLine, &O.Brief }) TestFalse(O.Id + TEXT(" no fabricator"), Has(*Line, TEXT("fabricator")));
	}
	return true;
}

// ==== WardenKitTests: the order half of EachKitSchematicIsRevealedByItsOwnOrder (the recipe half is
// Ashfall.Crafting.EachKitSchematicIsRevealedByItsOwnOrder). Not ported: ThePrimerIssuesNoKit (BermsTutorial, scene file). ====

ORDERS_TEST(EachKitOrderIsACraftItemOrderInItsPlace)
{
	const TCHAR* Kit[] = { TEXT("field_helmet"), TEXT("field_armguards"), TEXT("field_gloves"), TEXT("field_leggings") };
	const TCHAR* KitOrders[] = { TEXT("order_kit_helmet"), TEXT("order_kit_arms"), TEXT("order_kit_hands"), TEXT("order_kit_legs") };
	const FAshfallFieldOrderSet& Set = ShippedOrders();
	const TArray<FString> Ids = OrderIds(Set);
	TestEqual(TEXT("helm after charge"), Ids.IndexOfByKey(FString(TEXT("order_kit_helmet"))), Ids.IndexOfByKey(FString(TEXT("order_keep_charge"))) + 1);
	const int32 Foreman = Ids.IndexOfByKey(FString(TEXT("order_depot_foreman")));
	for (int32 I = 0; I < 4; I++)
	{
		const FAshfallFieldOrder& O = I == 0 ? *Set.FindOrder(KitOrders[0]) : Set.Orders[Foreman + I];
		TestEqualSensitive(TEXT("id"), O.Id, FString(KitOrders[I]));
		TestTrue(O.Id + TEXT(" craft item"), O.Goal == EAshfallFieldOrderGoal::CraftItem);
		TestTrue(O.Id + TEXT(" target"), O.TargetItemId == N(Kit[I]));
		if (I == 0) TestEqualSensitive(O.Id, O.ReportTo, FString(TEXT("npc_brann")));
		else TestTrue(O.Id + TEXT(" no report"), O.ReportTo.IsEmpty());
		TestFalse(O.Id + TEXT(" not urgent"), O.bUrgentStart);
		TestTrue(O.Id + TEXT(" no engage"), O.EngageLine.IsEmpty());
	}
	return true;
}

// ==== BermsJourneyTests: SteadyHandsRaisesSpentPlatesOnArrivalAndForAnotherStringWithoutManualReset, on the engine-free
// driver with plate hooks. Not ported: FinalBriefingRequiresFreight... (BermsJourney, WardenRescue, Mule: other systems)
// and the vehicle/handling tests (scene physics). ======================================================================

ORDERS_TEST(SteadyHandsRaisesSpentPlatesOnArrivalAndForAnotherStringWithoutManualReset)
{
	TSharedRef<FAshfallFieldOrderSet> Set = Orders();
	Set->Orders[0].TestFireAt = FVector::ZeroVector;
	Set->Orders[0].TestFireLine = FString();
	FOrderRun Run(Set, Data(), nullptr, true, false);
	FAshfallFieldOrders Driver(Set, Run.M(), Run.P());
	Driver.Progress().Begin();
	Give(*this, Run.P(), { { N(TEXT("scavenger_pistol_broken")), 1 }, { N(TEXT("droid_servo_damaged")), 1 } });
	Run.M().Unlock(GripRecipe);
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	TestTrue(*Why, Run.M().TopUpAssembly(Why));
	FAshfallAssemblyResult Result;
	Result.RecipeId = GripRecipe;
	Result.Quality = EAshfallCraftQuality::Standard;
	TestTrue(*Why, Run.M().CompleteAssembly(&Result, Why));
	Driver.OnBenchBuilt(GripRecipe);
	TArray<bool> Down = { true, true, true };
	Driver.Hooks.PlateCount = [&Down] { return Down.Num(); };
	Driver.Hooks.AllPlatesDown = [&Down] { return !Down.Contains(false); };
	Driver.Hooks.RaiseDownPlates = [&Down] { for (bool& D : Down) D = false; };
	Driver.Tick(true, 0.f, FVector::ZeroVector);
	TestFalse(TEXT("raised on arrival"), Down.Contains(true));
	for (bool& D : Down) D = true;
	Driver.Tick(true, 2.f, FVector::ZeroVector);
	TestFalse(TEXT("practice reset never gates a test string"), Down.Contains(true));
	EAshfallTestFireVerdict V;
	for (int32 I = 0; I < 3; I++) Driver.Progress().NoteShot(Run.Model.Get(), FVector(0, 0, 1), FVector::ZeroVector, V);
	const TArray<const FAshfallFieldOrder*> Done = Driver.Progress().Advance(Run.Model.Get(), [](FName) { return false; });
	TestTrue(TEXT("steady done"), Done.Num() > 0 && Done[0]->Id == TEXT("order_steady_hands"));
	return true;
}

// ==== IdentifyTests: the FieldOrderProgress tests (the model ones are Ashfall.Crafting.*). DialogueOffersOssasServoTalk...
// is ported with the dialogue; the Ossa greeting check is kept in OldSaves below. =========================================

namespace AshfallOrdersTests
{
	const TCHAR* IdentifyTopic = TEXT("npc_ossa:servo_look");

	/** IdentifyTests' copies: the servo identified by Ossa, the grip from servo, alloy and five nanites, Steady Hands without
	 * the visit first or start items, with an Identify brief. */
	struct FIdentifyRun : FOrderRun
	{
		static TArray<FAshfallItemSpec> IdentifyItems()
		{
			TArray<FAshfallItemSpec> Items = City().Items;
			for (FAshfallItemSpec& Item : Items) if (Item.Id == FName(TEXT("droid_servo_damaged"))) Item.IdentifyBy = TEXT("npc_ossa");
			return Items;
		}
		static TSharedRef<FAshfallCraftingCatalog> IdentifyCatalog()
		{
			TSharedRef<FAshfallCraftingCatalog> C = Data();
			FAshfallCraftRecipe& Grip = *C->FindRecipe(GripRecipe);
			Grip.Unlocks = { { TEXT("identify"), IdentifyTopic } };
			Grip.Inputs.RemoveAll([](const FAshfallCraftIngredient& I) { return I.Id == TEXT("scavenger_pistol_broken"); });
			for (FAshfallCraftIngredient& I : Grip.Inputs) if (I.Id == TEXT("nanite:tier1")) I.Quantity = 5;
			return C;
		}
		static TSharedRef<FAshfallFieldOrderSet> IdentifyOrders()
		{
			TSharedRef<FAshfallFieldOrderSet> S = Orders();
			FAshfallFieldOrder& Steady = S->Orders[0];
			Steady.bReportFirst = false;
			Steady.StartItems.Reset();
			Steady.IdentifyBrief = TEXT("Show the servo to Warden Ossa at the West Gate post. She knows what salvage can become.");
			Steady.IdentifyGuidance = TEXT("ossa");
			return S;
		}
		TArray<FAshfallItemSpec> ItemCopy = IdentifyItems();
		FIdentifyRun() : FOrderRun(IdentifyOrders(), IdentifyCatalog(), nullptr, true, true)
		{
			// the item specs with identifyBy: rebuild pack and model on them
			Model.Reset();
			Character.Reset();
			Pack = NewPack(ItemCopy);
			Character = MakeUnique<FAshfallCharacterModel>(CharacterCatalog, *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, ItemCopy, *Pack, [] { return true; }, FString(), Character.Get());
			Model->HandsOnAvailable = [](const FString&) { return false; };
		}
	};
}

ORDERS_TEST(SteadyHandsFlowsGatherIdentifyReportFabricateFitTestFire)
{
	FIdentifyRun Run;
	IdIs(*this, TEXT("begin"), Run.O().Begin(), TEXT("order_steady_hands"));
	StageIs(*this, TEXT("gather"), Run.Stage(), EAshfallOrderStage::Gather);
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 5 } });
	StageIs(*this, TEXT("no servo yet"), Run.Stage(), EAshfallOrderStage::Gather);
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 } });
	StageIs(*this, TEXT("identify"), Run.Stage(), EAshfallOrderStage::Identify);
	TestTrue(TEXT("Ossa"), Has(Run.Objective(), TEXT("Warden Ossa")));
	TestTrue(TEXT("the generic report tracker alone would accept Brann"), Run.O().NoteReport(TEXT("npc_brann")));
	Run.M().Identify(IdentifyTopic);
	TestTrue(TEXT("past identify"), Run.Stage() != EAshfallOrderStage::Identify);
	FAshfallFieldOrderProgress Fresh(Run.O().DataShared());
	Fresh.Begin();
	StageIs(*this, TEXT("report"), Fresh.Stage(Run.Model.Get(), Run.Pack.Get()), EAshfallOrderStage::Report);
	TestEqualSensitive(TEXT("dealer"), Fresh.GuidanceKey(Run.Model.Get(), Run.Pack.Get()), FString(TEXT("dealer")));
	TestTrue(TEXT("Brann"), Fresh.NoteReport(TEXT("npc_brann")));
	StageIs(*this, TEXT("fabricate"), Fresh.Stage(Run.Model.Get(), Run.Pack.Get()), EAshfallOrderStage::Fabricate);
	FString Reason;
	TestTrue(*Reason, Run.M().TryCraft(GripRecipe, Station, Reason));
	StageIs(*this, TEXT("fit"), Fresh.Stage(Run.Model.Get(), Run.Pack.Get()), EAshfallOrderStage::Fit);
	TestTrue(TEXT("fit"), Run.Fit(TEXT("grip_stabilised_pistol")));
	StageIs(*this, TEXT("test fire"), Fresh.Stage(Run.Model.Get(), Run.Pack.Get()), EAshfallOrderStage::TestFire);
	TestTrue(TEXT("shot"), Fresh.NoteShot(Run.Model.Get()));
	TestEqual(TEXT("done"), Ids(Fresh.Advance(Run.Model.Get(), [](FName) { return false; })), TArray<FString>({ TEXT("order_steady_hands") }));
	return true;
}

ORDERS_TEST(OldSavesThatAlreadyKnowTheGripSkipIdentify)
{
	FIdentifyRun Run;
	TestTrue(TEXT("unlock"), Run.M().Unlock(GripRecipe));
	FAshfallFieldOrderState S;
	S.Index = 0;
	S.Id = TEXT("order_steady_hands");
	Run.O().Restore(&S);
	StageIs(*this, TEXT("gather"), Run.Stage(), EAshfallOrderStage::Gather);
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 5 } });
	StageIs(*this, TEXT("no Identify step for a known schematic"), Run.Stage(), EAshfallOrderStage::Report);
	TestFalse(TEXT("no 'show this to Ossa' note"), Run.M().NeedsIdentifying(N(TEXT("droid_servo_damaged"))));
	FTestQuestState Q;
	Q.ItemSet.Add(TEXT("droid_servo_damaged"));
	Q.Recipes.Add(GripRecipe);
	TestEqualSensitive(TEXT("Ossa greets"), FAshfallDialogueFlow::StartNode(Npc(TEXT("npc_ossa")), &Q), FString(TEXT("greeting")));
	Run.O().NoteReport(TEXT("npc_brann"));
	StageIs(*this, TEXT("fabricate"), Run.Stage(), EAshfallOrderStage::Fabricate);
	return true;
}

// ==== CraftingSkillsToolsTests: SteadyHandsStillWorksEndToEndWithTheToolkitFromBrann. ==================================

ORDERS_TEST(SteadyHandsStillWorksEndToEndWithTheToolkitFromBrann)
{
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	const FName Toolkit(TEXT("field_toolkit"));
	if (Pack->Quantity(Toolkit) > 0) Give(*this, *Pack, { { Toolkit, -Pack->Quantity(Toolkit) } });
	FAshfallCharacterModel Character(Chars(), *Pack);
	FAshfallCraftingModel Model(Data(), City().Items, *Pack, [] { return true; }, FString(), &Character);
	Model.HandsOnAvailable = [](const FString&) { return false; };
	FAshfallFieldOrderProgress P(Orders());
	IdIs(*this, TEXT("begin"), P.Begin(), TEXT("order_steady_hands"));
	Model.OrderStarted(TEXT("order_steady_hands"));
	StageIs(*this, TEXT("report first"), P.Stage(&Model, Pack.Get()), EAshfallOrderStage::Report);
	TestTrue(TEXT("Brann"), P.NoteReport(TEXT("npc_brann")));
	GiveGripParts(*this, *Pack);
	StageIs(*this, TEXT("all parts, but no screwdriver yet"), P.Stage(&Model, Pack.Get()), EAshfallOrderStage::Gather);
	FString Flag;
	const FAshfallItemSpec* Gift = Model.Gift(TEXT("npc_brann:toolkit"), [](const FString&) { return false; }, Flag);
	TestTrue(TEXT("toolkit"), Gift && Gift->Id == Toolkit);
	StageIs(*this, TEXT("fabricate"), P.Stage(&Model, Pack.Get()), EAshfallOrderStage::Fabricate);
	FString Reason;
	TestTrue(*Reason, Model.TryCraft(GripRecipe, Station, Reason));
	StageIs(*this, TEXT("fit"), P.Stage(&Model, Pack.Get()), EAshfallOrderStage::Fit);
	return true;
}

// ==== CraftingProgressionPolishTests: FieldOrderProgressDetectsFittedModOnNonDefaultWeapon. ===========================

ORDERS_TEST(FieldOrderProgressDetectsFittedModOnNonDefaultWeapon)
{
	TArray<FAshfallItemSpec> Items = { AshfallTests::Item(TEXT("rifle"), TEXT("Rifle"), 0, 0), AshfallTests::Item(TEXT("scope"), TEXT("Scope"), 0, 0) };
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	Give(*this, *Pack, { { N(TEXT("rifle")), 1 }, { N(TEXT("scope")), 1 } });
	TSharedRef<FAshfallCraftingCatalog> Catalog = MakeShared<FAshfallCraftingCatalog>();
	FAshfallCraftWeapon& Pistol = Catalog->Weapons.AddDefaulted_GetRef();
	Pistol.Id = TEXT("weapon_scrap_pistol");
	Pistol.Name = TEXT("Pistol");
	Pistol.Slots = { TEXT("grip") };
	FAshfallCraftWeapon& Rifle = Catalog->Weapons.AddDefaulted_GetRef();
	Rifle.Id = TEXT("weapon_field_rifle");
	Rifle.Name = TEXT("Rifle");
	Rifle.ItemId = N(TEXT("rifle"));
	Rifle.Slots = { TEXT("optic") };
	FAshfallCraftModifier& Scope = Catalog->Modifiers.AddDefaulted_GetRef();
	Scope.Id = TEXT("m_scope");
	Scope.ItemId = N(TEXT("scope"));
	Scope.Slot = TEXT("optic");
	Scope.WeaponIds = { TEXT("weapon_field_rifle") };
	FAshfallCraftingModel Model(Catalog, Items, *Pack, [] { return true; });
	Model.HandsOnAvailable = [](const FString&) { return false; };
	TSharedRef<FAshfallFieldOrderSet> Set = MakeShared<FAshfallFieldOrderSet>();
	FAshfallFieldOrder& O = Set->Orders.AddDefaulted_GetRef();
	O.Id = TEXT("ord_scope");
	O.Title = TEXT("Scope");
	O.Goal = EAshfallFieldOrderGoal::FitMod;
	O.TargetItemId = N(TEXT("scope"));
	FAshfallFieldOrderProgress P(Set);
	P.Begin();
	TestEqual(TEXT("not fitted"), P.Advance(&Model, [](FName) { return false; }).Num(), 0);
	FString Reason;
	TestTrue(*Reason, Model.TryFit(TEXT("weapon_field_rifle"), N(TEXT("scope")), Reason));
	TestEqual(TEXT("fitted on the rifle"), Ids(P.Advance(&Model, [](FName) { return false; })), TArray<FString>({ TEXT("ord_scope") }));
	return true;
}

// ==== SteadyHandsCraftTests: the three order tests. The rest are Ashfall.Crafting.* or need GameSession/PlayerCombat
// (BenchAndHandMadeDialogueConditions, SessionRefuses..., FabricatorOffers..., NoOpener..., ScatterGrows...). ===========

namespace AshfallOrdersTests
{
	/** SteadyHandsCraftTests Run: engineering 20, the bench route, the grip known. */
	struct FBenchRun : FOrderRun
	{
		FBenchRun() : FOrderRun(Orders(), Data(), nullptr, true, false) { Model->Unlock(GripRecipe); }
	};

	FAshfallAssemblyResult GripResult(EAshfallCraftQuality Q)
	{
		FAshfallAssemblyResult R;
		R.RecipeId = GripRecipe;
		R.Quality = Q;
		R.Score = Q == EAshfallCraftQuality::Fine ? .9f : Q == EAshfallCraftQuality::Standard ? .7f : .4f;
		R.Faults = 1;
		R.Seconds = 900;
		return R;
	}

	FVector Dir(float Degrees)
	{
		// Unity Quaternion.Euler(0, deg, 0) * Vector3.forward
		const float R = FMath::DegreesToRadians(Degrees);
		return FVector(FMath::Sin(R), 0, FMath::Cos(R));
	}
}

ORDERS_TEST(OrderStagesWithAndWithoutABenchJob)
{
	FBenchRun Run;
	Run.O().Begin();
	Run.O().NoteReport(TEXT("npc_brann"));
	GiveGripParts(*this, Run.P());
	StageIs(*this, TEXT("fabricate"), Run.Stage(), EAshfallOrderStage::Fabricate);
	TestTrue(TEXT("bench route"), Run.O().BenchRoute(Run.Model.Get()));
	TestTrue(TEXT("build and fit"), Has(Run.Objective(), TEXT("Build and fit")));
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	Run.M().AssemblyStageLabel = TEXT("Strip the pistol");
	StageIs(*this, TEXT("inputs on the bench: still Fabricate, not Gather"), Run.Stage(), EAshfallOrderStage::Fabricate);
	TestTrue(TEXT("stage label"), Has(Run.Objective(), TEXT("Strip the pistol")));
	const FAshfallAssemblyResult Result = GripResult(EAshfallCraftQuality::Standard);
	TestTrue(*Why, Run.M().CompleteAssembly(&Result, Why));
	TestTrue(TEXT("benched"), Run.O().NoteBenchBuilt(GripRecipe, Run.Model.Get()));
	TestTrue(TEXT("benched record"), Run.O().Benched(TEXT("order_steady_hands")));
	StageIs(*this, TEXT("fabricate and fit in one visit: Fit is never seen"), Run.Stage(), EAshfallOrderStage::TestFire);
	const int32 Shots = ShippedOrders().Orders[0].TestFireShots;
	TestTrue(TEXT("at least three shots"), Shots >= 3);
	EAshfallTestFireVerdict V;
	for (int32 I = 0; I < Shots - 1; I++)
	{
		TestFalse(TEXT("counting"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), V));
		TestTrue(TEXT("counting verdict"), V == EAshfallTestFireVerdict::Counting);
	}
	TestTrue(TEXT("tight"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), V));
	TestTrue(TEXT("tight verdict"), V == EAshfallTestFireVerdict::Tight);
	TestEqual(TEXT("done"), Ids(Run.O().Advance(Run.Model.Get(), [](FName) { return false; })), TArray<FString>({ TEXT("order_steady_hands") }));
	// the timer route keeps Fit; a hand-made record no longer opens the timer
	FBenchRun Made;
	Made.M().MarkHandMade(GripRecipe);
	Made.O().Begin();
	TestTrue(TEXT("made by hand before: still the bench"), Made.O().BenchRoute(Made.Model.Get()));
	FBenchRun Timed;
	Timed.M().HandsOnAvailable = [](const FString&) { return false; };
	Timed.O().Begin();
	Timed.O().NoteReport(TEXT("npc_brann"));
	GiveGripParts(*this, Timed.P());
	TestFalse(TEXT("timer"), Timed.O().BenchRoute(Timed.Model.Get()));
	TestTrue(*Why, Timed.M().TryCraft(GripRecipe, Station, Why));
	StageIs(*this, TEXT("fit"), Timed.Stage(), EAshfallOrderStage::Fit);
	return true;
}

ORDERS_TEST(APoorGroupAsksForOneMoreStringAndBenchedSurvivesTheSave)
{
	FBenchRun Run;
	Run.O().Begin();
	const FAshfallFieldOrder& O = ShippedOrders().Orders[0];
	const int32 Shots = O.TestFireShots;
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	TestTrue(TEXT("fit"), Run.Fit(TEXT("grip_stabilised_pistol")));
	TestTrue(TEXT("benched"), Run.O().NoteBenchBuilt(GripRecipe, Run.Model.Get()));
	TestFalse(TEXT("once"), Run.O().NoteBenchBuilt(GripRecipe, Run.Model.Get()));
	FAshfallFieldOrderProgress Copy(Orders());
	const FAshfallFieldOrderState Back = RoundTrip(*this, Run.O().Capture());
	Copy.Restore(&Back);
	TestTrue(TEXT("benched saved"), Copy.Benched(O.Id));
	const float Wide = O.TestFireTightDegrees + 2;
	EAshfallTestFireVerdict V = EAshfallTestFireVerdict::None;
	bool bDone = false;
	for (int32 I = 0; I < Shots; I++) bDone = Copy.NoteShot(Run.Model.Get(), Dir(I == 0 ? 0 : Wide), V);
	TestFalse(TEXT("not done"), bDone);
	TestTrue(TEXT("again"), V == EAshfallTestFireVerdict::Again);
	TestEqual(TEXT("group"), Copy.LastGroupDegrees(), Wide, .01f);
	for (int32 I = 0; I < Shots; I++) bDone = Copy.NoteShot(Run.Model.Get(), Dir(I == 0 ? 0 : Wide), V);
	TestTrue(TEXT("the second string completes the test fire whatever the group"), bDone);
	TestTrue(TEXT("poor"), V == EAshfallTestFireVerdict::Poor);
	FAshfallFieldOrderProgress Timed(Orders());
	Timed.Begin();
	TestTrue(TEXT("one shot"), Timed.NoteShot(Run.Model.Get(), FVector(0, 0, 1), V));
	TestTrue(TEXT("none"), V == EAshfallTestFireVerdict::None);
	for (const FString* Line : { &O.TestFireLine, &O.TestFireTightLine, &O.TestFirePoorLine, &O.CompleteLine }) TestFalse(TEXT("line"), Line->IsEmpty());
	return true;
}

ORDERS_TEST(TheBenchBuiltGripIsTestedFromTheRangeFiringLine)
{
	const FAshfallFieldOrder& O = ShippedOrders().Orders[0];
	TestTrue(TEXT("radius"), O.TestFireRadius >= 3.5f && O.TestFireRadius <= 6.f);
	TestTrue(TEXT("bay 1 near"), FVector2D(O.TestFireAt.X - (-66.2), O.TestFireAt.Z - 7.6).Size() < 2.5);
	TestTrue(TEXT("bay 1"), FAshfallFieldOrderProgress::AtFiringLine(&O, FVector(-66.2, -1.5, 7.6)));
	TestTrue(TEXT("bay 3"), FAshfallFieldOrderProgress::AtFiringLine(&O, FVector(-64.75, -1.5, 10.45)));
	TestFalse(TEXT("at the plates"), FAshfallFieldOrderProgress::AtFiringLine(&O, FVector(-78, -1.5, 11)));
	TestTrue(TEXT("brief"), Has(O.TestFireBrief, TEXT("firing line")));
	TestTrue(TEXT("step"), Has(O.TestFireStep, TEXT("firing line")));
	TestFalse(TEXT("label"), O.TestFireLabel.IsEmpty());
	FBenchRun Run;
	Run.O().Begin();
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	TestTrue(TEXT("fit"), Run.Fit(TEXT("grip_stabilised_pistol")));
	TestFalse(TEXT("a timer-made grip: one shot anywhere"), Run.O().RangeTest());
	TestTrue(TEXT("benched"), Run.O().NoteBenchBuilt(GripRecipe, Run.Model.Get()));
	TestTrue(TEXT("range test"), Run.O().RangeTest());
	TestTrue(TEXT("Warden range"), Has(Run.Objective(), TEXT("Warden range")));
	const FVector Line = O.TestFireAt;
	const FVector Away(-90, -1.5, 0);
	EAshfallTestFireVerdict V;
	TestFalse(TEXT("first"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), Line, V));
	TestTrue(TEXT("counting"), V == EAshfallTestFireVerdict::Counting);
	TestFalse(TEXT("away"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), Away, V));
	TestTrue(TEXT("off range"), V == EAshfallTestFireVerdict::OffRange);
	TestEqual(TEXT("a shot from elsewhere starts the string again"), Run.O().TestShots(), 0);
	for (int32 I = 0; I < O.TestFireShots - 1; I++)
	{
		TestFalse(TEXT("string"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), Line, V));
		TestTrue(TEXT("counting"), V == EAshfallTestFireVerdict::Counting);
	}
	TestTrue(TEXT("last"), Run.O().NoteShot(Run.Model.Get(), FVector(0, 0, 1), Line, V));
	TestTrue(TEXT("tight"), V == EAshfallTestFireVerdict::Tight);
	TestFalse(TEXT("done"), Run.O().RangeTest());
	return true;
}

// ==== BenchStationTests: GuidanceFollowsTheStation. ===================================================================

ORDERS_TEST(GuidanceFollowsTheStation)
{
	FAshfallFieldOrderSet Set;
	TestEqualSensitive(TEXT("default"), Set.GuidanceFor(TEXT("station_field_fabricator")), FString(TEXT("fabricator")));
	TestEqualSensitive(TEXT("null"), Set.GuidanceFor(FString()), FString(TEXT("fabricator")));
	FAshfallStationGuidance& G = Set.StationGuidance.AddDefaulted_GetRef();
	G.StationId = TEXT("station_armour_bench");
	G.Key = TEXT("armoury_bench");
	TestEqualSensitive(TEXT("armoury"), Set.GuidanceFor(TEXT("station_armour_bench")), FString(TEXT("armoury_bench")));
	TestEqualSensitive(TEXT("other"), Set.GuidanceFor(TEXT("station_field_fabricator")), FString(TEXT("fabricator")));
	return true;
}

// ==== Driver (new): start items, rewards once, radio tags and the quest-state adapter. =================================

ORDERS_TEST(DriverBeginsGrantsStartItemsPaysOnceAndAnswersQuestState)
{
	FOrderRun Run;
	FAshfallFieldOrders Driver(Run.O().DataShared(), Run.M(), Run.P());
	TArray<FString> Tags, Notices;
	Driver.Hooks.Radio = [&Tags](const FString&, const FString&, float, const FString& Tag, bool) { Tags.Add(Tag); };
	Driver.Hooks.Notify = [&Notices](const FString& Text, const FString&) { Notices.Add(Text); };
	Driver.Tick(false, 0.f, TOptional<FVector>());
	TestTrue(TEXT("not before the primer"), FAshfallOrdersQuestState::CurrentOrderId(&Driver).IsEmpty());
	Driver.Tick(true, 0.f, TOptional<FVector>());
	TestEqualSensitive(TEXT("current"), FAshfallOrdersQuestState::CurrentOrderId(&Driver), FString(TEXT("order_steady_hands")));
	TestEqual(TEXT("broken pistol granted"), Run.P().Quantity(N(TEXT("scavenger_pistol_broken"))), 1);
	TestTrue(TEXT("report stage"), FAshfallOrdersQuestState::Stage(&Driver) == EAshfallOrderStage::Report);
	TestTrue(TEXT("heading"), Driver.Heading().StartsWith(TEXT("FIELD ORDER 1/13")));
	Driver.OnTalked(TEXT("npc_brann"));
	TestTrue(TEXT("reported"), FAshfallOrdersQuestState::CurrentReported(&Driver));
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	Run.Fit(TEXT("grip_stabilised_pistol"));
	Driver.OnShot(FVector(0, 0, 1), TOptional<FVector>(), 1.f);
	int32 Completed = 0;
	Driver.Completed.AddLambda([&Completed](const FAshfallFieldOrder&) { Completed++; });
	Driver.Tick(true, 1.f, TOptional<FVector>());
	TestEqual(TEXT("completed once"), Completed, 1);
	TestTrue(TEXT("done tag"), Tags.Contains(TEXT("order:0:done")));
	TestTrue(TEXT("med run open"), FAshfallOrdersQuestState::ErrandStage(&Driver, TEXT("order_med_run")) == EAshfallOrderStage::Pickup);
	Driver.MarkDirty();
	Driver.Tick(true, 2.f, TOptional<FVector>());
	TestEqual(TEXT("never twice"), Completed, 1);
	TestTrue(TEXT("stale brief"), Driver.StaleRadioTag(TEXT("order:0:brief")));
	// the errand hands over in conversation
	Driver.OnTalked(TEXT("npc_tamsin"));
	TestEqual(TEXT("crate into the pack"), Run.P().Quantity(N(TEXT("field_supply_crate"))), 1);
	const int32 Medkits = Run.P().Quantity(N(TEXT("medkit")));
	Driver.OnTalked(TEXT("npc_ossa"));
	TestEqual(TEXT("crate taken"), Run.P().Quantity(N(TEXT("field_supply_crate"))), 0);
	TestEqual(TEXT("medkit reward"), Run.P().Quantity(N(TEXT("medkit"))), Medkits + 2);
	TestTrue(TEXT("errand done"), FAshfallOrdersQuestState::ErrandStage(&Driver, TEXT("order_med_run")) == EAshfallOrderStage::FreePlay);
	// save restore replays nothing
	const FAshfallFieldOrderState Saved = Driver.Capture();
	FAshfallFieldOrders Other(Run.O().DataShared(), Run.M(), Run.P());
	int32 Lines = 0;
	Other.Hooks.Radio = [&Lines](const FString&, const FString&, float, const FString&, bool) { Lines++; };
	Other.Restore(&Saved);
	Other.Tick(true, 3.f, TOptional<FVector>());
	TestEqual(TEXT("no lines after a load"), Lines, 0);
	TestEqualSensitive(TEXT("camp"), FAshfallOrdersQuestState::CurrentOrderId(&Other), FString(TEXT("order_scavenger_camp")));
	return true;
}

ORDERS_TEST(LootCollectCompletesScavengerCamp)
{
	const FString SaveDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
	IFileManager::Get().MakeDirectory(*SaveDir, true);
	FTestWorldWrapper Wrapper;
	bool bOk = TestTrue(TEXT("CreateTestWorld"), Wrapper.CreateTestWorld(EWorldType::Game));
	if (bOk)
	{
		UWorld* World = Wrapper.GetTestWorld();
		UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World);
		bOk &= TestNotNull(TEXT("session subsystem"), Session);
		if (Session)
		{
			FAshfallSessionCore& Core = Session->GetCore();
			Core.SaveDirectory = SaveDir;
			Core.NewSession(1729);
			Core.SetBermsStep(TEXT("Complete"));
			FAshfallFieldOrderState State;
			State.Index = 1;
			State.Id = TEXT("order_scavenger_camp");
			State.Completed = TArray<FString>{ TEXT("order_steady_hands") };
			Core.Orders()->Progress().Restore(&State);
			Core.Orders()->Evaluate();
			Core.Tick(0.016f, true, false, true, TOptional<FVector>());
		}
		if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
		{
			World->GetTimerManager().ClearAllTimersForObject(Ui);
		}
		bOk &= TestTrue(TEXT("BeginPlayInTestWorld"), Wrapper.BeginPlayInTestWorld());
		if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
		{
			World->GetTimerManager().ClearAllTimersForObject(Ui);
		}

		if (Session)
		{
			FAshfallSessionCore& Core = Session->GetCore();
			bOk &= TestEqualSensitive(TEXT("on order_scavenger_camp"), FAshfallOrdersQuestState::CurrentOrderId(Core.Orders()), FString(TEXT("order_scavenger_camp")));

			FAshfallSalvageContents Contents({ FAshfallItemStack(FName(TEXT("scavenger_notes")), 1) });
			const FAshfallLootPickup Pickup = FAshfallLootDrops::Collect(World, Contents, TEXT("Scavenger's bedroll"), FVector(-160.0, -1.16, 35.0));
			bOk &= TestEqual(TEXT("scavenger_notes picked up"), Pickup.Taken.Num(), 1);
			bOk &= TestEqual(TEXT("scavenger_notes in pack"), Core.Shop().Quantity(FName(TEXT("scavenger_notes"))), 1);

			// Next core tick evaluates dirty orders without any manual Orders()->MarkDirty() call.
			Core.Tick(0.016f, true, false, true, TOptional<FVector>());
			bOk &= TestTrue(TEXT("order_scavenger_camp completed"), Core.Orders()->Progress().Completed(TEXT("order_scavenger_camp")));
			bOk &= TestEqualSensitive(TEXT("advanced to order_keep_charge"), FAshfallOrdersQuestState::CurrentOrderId(Core.Orders()), FString(TEXT("order_keep_charge")));
			if (Core.Journal())
			{
				bOk &= TestEqualSensitive(TEXT("journal immediately tracks order_keep_charge"), Core.Journal()->TrackedId(), FString(TEXT("order:order_keep_charge")));
			}
		}

		Wrapper.DestroyTestWorld(false);
	}
	IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
	return bOk;
}

ORDERS_TEST(SteadyHandsRangeVoicesSerializeWithoutOverlap)
{
	FOrderRun Run;
	FAshfallFieldOrders Driver(Run.O().DataShared(), Run.M(), Run.P());
	TArray<FString> QueuedClips;
	TArray<FString> StandaloneClips;
	Driver.Hooks.RadioVoiced = [&QueuedClips](const FString&, const FString&, float, const FString&, bool, const FString& Clip)
	{
		if (!Clip.IsEmpty()) QueuedClips.Add(Clip);
	};
	Driver.Hooks.Voice = [&StandaloneClips](const FString& Clip, float)
	{
		StandaloneClips.Add(Clip);
	};

	Driver.Tick(true, 0.f, TOptional<FVector>());
	Driver.OnTalked(TEXT("npc_brann"));
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	Run.RunCraft(*this, GripRecipe);
	Driver.OnBenchBuilt(GripRecipe);
	Run.Fit(TEXT("grip_stabilised_pistol"));

	const FAshfallFieldOrder* Steady = Driver.Progress().Current();
	TestNotNull(TEXT("on steady hands"), Steady);
	if (!Steady) return false;
	const FVector FiringPos = Steady->TestFireAt;
	Driver.Tick(true, 1.f, FiringPos);
	QueuedClips.Reset();
	StandaloneClips.Reset();

	const FVector TightDir(0.f, 0.f, 1.f);
	for (int32 Shot = 0; Shot < Steady->TestFireShots; ++Shot)
	{
		Driver.OnShot(TightDir, FiringPos, 2.f + Shot * 0.3f);
	}
	Driver.Tick(true, 3.f, FiringPos);

	TestEqual(TEXT("zero standalone unserialized voice calls"), StandaloneClips.Num(), 0);
	TestEqual(TEXT("all four range-completion clips queued in order"), QueuedClips.Num(), 4);
	if (QueuedClips.Num() == 4)
	{
		TestTrue(TEXT("1st is tight group line"), QueuedClips[0].Contains(TEXT("range_tight")));
		TestTrue(TEXT("2nd is order complete line"), QueuedClips[1].Contains(TEXT("range_done")));
		TestTrue(TEXT("3rd is scavenger camp start"), QueuedClips[2].Contains(TEXT("order_scavenger_camp-start")));
		TestTrue(TEXT("4th is med run errand start"), QueuedClips[3].Contains(TEXT("order_med_run-start")));
	}
	return true;
}

#undef ORDERS_TEST

#endif
