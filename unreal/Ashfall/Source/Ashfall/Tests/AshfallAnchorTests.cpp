// The Anchor workspace's and the ocular HUD's pure rules, translated from Unity's Edit Mode tests (PackPanelTests.cs:
// AnchorShellTests, AnchorInventoryLayoutTests; LoadoutFixTests.cs body map; OcularHudTests.cs compass, prompt, mission
// text, communications). Names Ashfall.Ui.Anchor.* and Ashfall.Ui.Hud.*. No world, no widgets.
#include "CoreMinimal.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallDataLoader.h"
#include "Tests/AshfallTestHelpers.h"
#include "UI/Anchor/AshfallAnchorRules.h"
#include "UI/AshfallVector.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace R = AshfallAnchorRules;
using EApp = EAshfallAnchorApp;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorBar, "Ashfall.Ui.Anchor.BarHasTheNineApplicationsInOrderWithTheirElementNamesAndKeys", AshfallTests::Flags)
bool FAshfallAnchorBar::RunTest(const FString& Parameters)
{
	const TArray<EApp> Want = { EApp::Inventory, EApp::Equipment, EApp::Implants, EApp::Stats, EApp::Craft, EApp::Map, EApp::Journal, EApp::Diagnostics, EApp::Assistant };
	TestTrue(TEXT("bar order"), R::Bar() == Want);
	TArray<FString> Names;
	for (EApp A : R::Bar())
	{
		Names.Add(R::ElementName(A));
		EApp Parsed;
		TestTrue(FString::Printf(TEXT("round trip %s"), *R::Label(A)), R::TryParse(R::ElementName(A), Parsed) && Parsed == A);
		TestTrue(FString::Printf(TEXT("%s icon exists"), *R::Label(A)), AshfallVector::Icon(R::Icon(A)) != nullptr);
	}
	const TArray<FString> WantNames = { TEXT("lattice-app-inventory"), TEXT("lattice-app-equipment"), TEXT("lattice-app-implants"), TEXT("lattice-app-stats"),
		TEXT("lattice-app-craft"), TEXT("lattice-app-map"), TEXT("lattice-app-journal"), TEXT("lattice-app-lattice"), TEXT("lattice-app-slate") };
	TestTrue(TEXT("element names keep the ones tools use"), Names == WantNames);
	TestEqualSensitive(TEXT("home app's player-facing name"), R::Label(EApp::Diagnostics), FString(TEXT("Diagnostics")));
	TestEqualSensitive(TEXT("Inventory key"), R::Key(EApp::Inventory), FString(TEXT("Tab")));
	TestEqualSensitive(TEXT("Diagnostics key"), R::Key(EApp::Diagnostics), FString(TEXT("F1")));
	TestTrue(TEXT("pack pages other than Inventory have no key"), R::Key(EApp::Equipment).IsEmpty());
	TestEqualSensitive(TEXT("every pack page closes with Tab"), R::CloseKey(EApp::Stats), FString(TEXT("Tab")));
	TestEqualSensitive(TEXT("the assistant closes with L"), R::CloseKey(EApp::Assistant), FString(TEXT("L")));
	TestTrue(TEXT("five pack pages"), R::IsPackPage(EApp::Craft) && !R::IsPackPage(EApp::Map));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorCtrlArrows, "Ashfall.Ui.Anchor.CtrlArrowsWalkTheBarWrapAndSkipEntriesThatCannotOpen", AshfallTests::Flags)
bool FAshfallAnchorCtrlArrows::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("Inventory > Equipment"), R::Step(EApp::Inventory, 1) == EApp::Equipment);
	TestTrue(TEXT("Craft > Map"), R::Step(EApp::Craft, 1) == EApp::Map);
	TestTrue(TEXT("wraps forward"), R::Step(EApp::Assistant, 1) == EApp::Inventory);
	TestTrue(TEXT("wraps back"), R::Step(EApp::Inventory, -1) == EApp::Assistant);
	EApp At = EApp::Map;
	for (int32 I = 0; I < 9; ++I) At = R::Step(At, 1);
	TestTrue(TEXT("nine steps come round"), At == EApp::Map);
	auto NoCraft = [](EApp A) { return A != EApp::Craft; };
	TestTrue(TEXT("skips Craft forward"), R::Step(EApp::Stats, 1, NoCraft) == EApp::Map);
	TestTrue(TEXT("skips Craft back"), R::Step(EApp::Map, -1, NoCraft) == EApp::Stats);
	auto NoCharacter = [](EApp A) { return A != EApp::Equipment && A != EApp::Implants && A != EApp::Stats; };
	TestTrue(TEXT("skips the character pages"), R::Step(EApp::Inventory, 1, NoCharacter) == EApp::Craft);
	TestTrue(TEXT("and back"), R::Step(EApp::Craft, -1, NoCharacter) == EApp::Inventory);
	TSet<EApp> Visited;
	At = EApp::Inventory;
	for (int32 I = 0; I < 9; ++I) { At = R::Step(At, 1, NoCraft); Visited.Add(At); }
	TestTrue(TEXT("reaches the far entries"), Visited.Contains(EApp::Map) && Visited.Contains(EApp::Journal) && Visited.Contains(EApp::Diagnostics) && Visited.Contains(EApp::Assistant));
	TestFalse(TEXT("never Craft"), Visited.Contains(EApp::Craft));
	TestTrue(TEXT("nothing usable: stays put"), R::Step(EApp::Map, 1, [](EApp) { return false; }) == EApp::Map);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorFooterHints, "Ashfall.Ui.Anchor.FooterLinesBecomeKeyHintsAndTrailingHintsDropWhole", AshfallTests::Flags)
bool FAshfallAnchorFooterHints::RunTest(const FString& Parameters)
{
	const TArray<FAshfallAnchorHint> H = R::ParseHints(TEXT("↑↓ · Mission     T · Track     J / Esc · Close"));
	TestEqual(TEXT("three hints"), H.Num(), 3);
	if (H.Num() == 3)
	{
		TestTrue(TEXT("one key per cap"), H[0].Keys == TArray<FString>({ TEXT("↑"), TEXT("↓") }));
		TestEqualSensitive(TEXT("label"), H[0].Label, FString(TEXT("Mission")));
		TestTrue(TEXT("alternatives"), H[2].Keys == TArray<FString>({ TEXT("J"), TEXT("Esc") }));
		TestTrue(TEXT("joined by a slash"), H[2].Joins.Num() == 1 && H[2].Joins[0] == TEXT("/"));
		TestTrue(TEXT("close hint"), R::IsCloseHint(H[2]));
		TestTrue(TEXT("Mission is navigation"), H[0].Class == EAshfallHintClass::Nav);
		TestTrue(TEXT("Track is a screen key"), H[1].Class == EAshfallHintClass::ScreenKey);
	}
	const TArray<FAshfallAnchorHint> Slate = R::ParseHints(TEXT("Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close"));
	TestTrue(TEXT("a modifier chord"), Slate.Num() == 3 && Slate[1].Keys == TArray<FString>({ TEXT("Alt"), TEXT("←"), TEXT("→") }));
	TestTrue(TEXT("label keeps its slash"), Slate.Num() == 3 && Slate[1].Label == TEXT("Back / forward"));
	const TArray<FAshfallAnchorHint> Ctrl = R::ParseHints(TEXT("Ctrl + arrows · Switch app"));
	TestTrue(TEXT("Ctrl + arrows"), Ctrl.Num() == 1 && Ctrl[0].Keys == TArray<FString>({ TEXT("Ctrl"), TEXT("←"), TEXT("→") }));
	const TArray<FAshfallAnchorHint> Words = R::ParseHints(TEXT("Select to inspect"));
	TestTrue(TEXT("no keys"), Words.Num() == 1 && Words[0].Keys.Num() == 0);
	TestEqual(TEXT("empty"), R::ParseHints(FString()).Num(), 0);

	const TArray<float> W = { 100.f, 80.f, 120.f, 60.f };
	TestEqual(TEXT("all fit"), R::FitCount(W, 400.f, 0.f), 4);
	TestEqual(TEXT("exact fit"), R::FitCount(W, 300.f, 0.f), 3);
	TestEqual(TEXT("the third would cross the edge"), R::FitCount(W, 299.f, 0.f), 2);
	TestEqual(TEXT("none"), R::FitCount(W, 99.f, 0.f), 0);
	TestEqual(TEXT("gaps count"), R::FitCount(W, 310.f, 10.f), 2);
	TestEqual(TEXT("no widths"), R::FitCount(TArray<float>(), 300.f, 0.f), 0);
	TArray<bool> Kept;
	const int32 N = R::FitByClass({ 90.f, 80.f, 70.f }, { 4, 2, 0 }, 170.f, 10.f, Kept);
	TestEqual(TEXT("Nav drops before ScreenKey and Close (RULES 1.3)"), N, 2);
	TestTrue(TEXT("kept"), Kept == TArray<bool>({ false, true, true }));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorLayout, "Ashfall.Ui.Anchor.InventoryLayoutCellsBoxesLeadersRowsAndPictures", AshfallTests::Flags)
bool FAshfallAnchorLayout::RunTest(const FString& Parameters)
{
	// Leaders run along their axis, then at 45 degrees.
	TArray<FVector2f> P = R::Route(FVector2f(0.f, 0.f), FVector2f(100.f, 30.f), false, 10.f);
	TestEqual(TEXT("three points"), P.Num(), 3);
	TestTrue(TEXT("horizontal from a worn box, then 45 degrees"), P.Num() == 3 && P[1].Equals(FVector2f(70.f, 0.f), 0.01f));
	P = R::Route(FVector2f(0.f, 0.f), FVector2f(-20.f, -90.f), true, 6.f);
	TestTrue(TEXT("vertical from a mod box"), P.Num() == 3 && P[1].Equals(FVector2f(0.f, -70.f), 0.01f));
	P = R::Route(FVector2f(0.f, 0.f), FVector2f(30.f, 100.f), false, 10.f);
	TestEqual(TEXT("stub, 45 degrees, then straight down"), P.Num(), 4);
	if (P.Num() == 4)
	{
		TestTrue(TEXT("stub"), P[1].Equals(FVector2f(10.f, 0.f), 0.01f));
		TestTrue(TEXT("45"), P[2].Equals(FVector2f(30.f, 20.f), 0.01f));
		TestTrue(TEXT("end"), P[3].Equals(FVector2f(30.f, 100.f), 0.01f));
		for (int32 I = 1; I < P.Num(); ++I)
		{
			const FVector2f D = P[I] - P[I - 1];
			TestTrue(TEXT("each run is orthogonal or 45 degrees"), FMath::Abs(D.X) < 0.001f || FMath::Abs(D.Y) < 0.001f || FMath::Abs(FMath::Abs(D.X) - FMath::Abs(D.Y)) < 0.001f);
		}
	}
	TestEqual(TEXT("no line for a point"), R::Route(FVector2f(5.f, 5.f), FVector2f(5.f, 5.f), false, 10.f).Num(), 1);
	const FVector2f Cl = R::ClampInto(FVector2f(1.2f, 0.5f), FBox2f(FVector2f(0.1f, 0.2f), FVector2f(0.9f, 0.8f)), 0.02f);
	TestTrue(TEXT("a leader's end stays on the model"), FMath::IsNearlyEqual(Cl.X, 0.88f, 1e-4f) && FMath::IsNearlyEqual(Cl.Y, 0.5f, 1e-4f));
	// Whole rows.
	TestEqual(TEXT("whole rows 1"), R::WholeRows(100.f, 19.f, 0.f), 95.f);
	TestEqual(TEXT("whole rows 2"), R::WholeRows(37.9f, 19.f, 0.f), 19.f);
	TestEqual(TEXT("whole rows 3"), R::WholeRows(10.f, 19.f, 0.f), 0.f);
	TestEqual(TEXT("whole rows 4"), R::WholeRows(100.f, 19.f, 8.f), 76.f);
	// Cells to the real capacity.
	TestEqual(TEXT("five items and 35 free slots"), R::CellCount(5, 40, false), 40);
	TestEqual(TEXT("a filtered grid shows only what matches"), R::CellCount(5, 40, true), 5);
	TestEqual(TEXT("no known capacity: no free cells"), R::CellCount(5, 0, false), 5);
	TestEqual(TEXT("an overfull pack shows every item"), R::CellCount(44, 40, false), 44);
	TestEqual(TEXT("empty pack"), R::CellCount(0, 24, false), 24);
	// Worn boxes inside the stage, two columns, no overlap, gaps at any stage size.
	const FVector4f Cases[] = { FVector4f(300.f, 540.f, 5.f, 6.f), FVector4f(260.f, 380.f, 5.f, 6.f), FVector4f(420.f, 700.f, 5.f, 6.f), FVector4f(300.f, 540.f, 1.f, 0.f) };
	for (const FVector4f& Cs : Cases)
	{
		const int32 L = int32(Cs.Z), Rn = int32(Cs.W);
		const TArray<FBox2f> Rects = R::FigureBoxes(FVector2f(Cs.X, Cs.Y), R::BoxSize, L, Rn);
		TestEqual(TEXT("box count"), Rects.Num(), L + Rn);
		for (int32 I = 0; I < Rects.Num(); ++I)
		{
			TestTrue(TEXT("inside"), Rects[I].Min.X >= -0.01f && Rects[I].Min.Y >= -0.01f && Rects[I].Max.X <= Cs.X + 0.01f && Rects[I].Max.Y <= Cs.Y + 0.01f);
			TestTrue(TEXT("column"), FMath::IsNearlyEqual(Rects[I].Min.X, I < L ? 0.f : Cs.X - R::BoxSize, 0.01f));
			for (int32 J = I + 1; J < Rects.Num(); ++J)
			{
				TestFalse(TEXT("no overlap"), Rects[I].Intersect(Rects[J]) && Rects[I].Overlap(Rects[J]).GetArea() > 0.01f);
			}
		}
		const FBox2f Area = R::FigureArea(FVector2f(Cs.X, Cs.Y), R::BoxSize, R::FigureGap);
		TestTrue(TEXT("figure between the columns"), Area.Min.X >= R::BoxSize && Area.Max.X <= Cs.X - R::BoxSize);
	}
	const FVector3f Gaps[] = { FVector3f(300.f, 420.f, 6.f), FVector3f(260.f, 330.f, 6.f), FVector3f(360.f, 600.f, 6.f), FVector3f(300.f, 420.f, 5.f) };
	for (const FVector3f& G : Gaps)
	{
		const int32 Col = int32(G.Z);
		const float Box = R::BoxFor(FVector2f(G.X, G.Y), Col);
		TestTrue(TEXT("box size in range"), Box >= R::MinBoxSize && Box <= R::BoxSize);
		const TArray<FBox2f> Rects = R::FigureBoxes(FVector2f(G.X, G.Y), Box, Col, Col);
		for (int32 I = 1; I < Col; ++I)
		{
			TestTrue(TEXT("gap above each box"), Rects[I].Min.Y - Rects[I - 1].Max.Y >= R::MinBoxGap - 0.01f);
		}
		TestTrue(TEXT("inside the stage"), Rects[Col - 1].Max.Y <= G.Y + 0.01f);
	}
	TestFalse(TEXT("every label fits whole"), R::BarNeedsIcons(73.f, 870.f, 9, 8.f));
	TestTrue(TEXT("Larger Text: icons for the inactive entries"), R::BarNeedsIcons(92.f, 870.f, 9, 8.f));
	TestFalse(TEXT("wider bar"), R::BarNeedsIcons(92.f, 1200.f, 9, 8.f));
	const FBox2f Tall = R::FitRect(FBox2f(FVector2f(10.f, 20.f), FVector2f(310.f, 320.f)), 640.f / 1040.f);
	TestTrue(TEXT("tall picture fills the height"), FMath::IsNearlyEqual(Tall.GetSize().Y, 300.f, 0.01f) && FMath::IsNearlyEqual(Tall.GetCenter().X, 160.f, 0.01f));
	const FBox2f Wide = R::FitRect(FBox2f(FVector2f(0.f, 0.f), FVector2f(300.f, 300.f)), 2.f);
	TestTrue(TEXT("wide picture fills the width"), FMath::IsNearlyEqual(Wide.GetSize().X, 300.f, 0.01f) && FMath::IsNearlyEqual(Wide.GetCenter().Y, 150.f, 0.01f));
	TestTrue(TEXT("leader start, left column"), R::LeaderStart(FBox2f(FVector2f(0.f, 10.f), FVector2f(60.f, 70.f)), false).Equals(FVector2f(60.f, 40.f)));
	TestTrue(TEXT("leader start, right column"), R::LeaderStart(FBox2f(FVector2f(240.f, 10.f), FVector2f(300.f, 70.f)), true).Equals(FVector2f(240.f, 40.f)));
	// RULES 4: pans clamp at the ends; the 3 px track's thumb.
	TestEqual(TEXT("no pan above the top"), R::ClampScroll(-20.f, 500.f, 200.f), 0.f);
	TestEqual(TEXT("no pan past the end"), R::ClampScroll(900.f, 500.f, 200.f), 300.f);
	TestEqual(TEXT("a list that fits never pans"), R::ClampScroll(40.f, 150.f, 200.f), 0.f);
	TestTrue(TEXT("no thumb when it fits"), R::ScrollThumb(0.f, 150.f, 200.f, 200.f).IsZero());
	const FVector2f Thumb = R::ScrollThumb(300.f, 500.f, 200.f, 200.f);
	TestTrue(TEXT("the thumb ends at the track's foot at the end"), FMath::IsNearlyEqual(Thumb.X + Thumb.Y, 200.f, 0.01f) && FMath::IsNearlyEqual(Thumb.Y, 80.f, 0.01f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorItems, "Ashfall.Ui.Anchor.SortIsStableAndKindsComeFromCatalogTagsOnly", AshfallTests::Flags)
bool FAshfallAnchorItems::RunTest(const FString& Parameters)
{
	FAshfallItemSpec B = AshfallTests::Item(TEXT("b"), TEXT("Bolt"), 1, 1); B.WeightKg = 1.f;
	FAshfallItemSpec A = AshfallTests::Item(TEXT("a"), TEXT("anvil"), 1, 1); A.WeightKg = 5.f;
	FAshfallItemSpec C = AshfallTests::Item(TEXT("c"), TEXT("Cable"), 1, 1); C.WeightKg = 1.f;
	const TArray<const FAshfallItemSpec*> Items = { &B, &A, &C };
	TMap<FName, int32> Counts = { { FName(TEXT("a")), 1 }, { FName(TEXT("b")), 3 }, { FName(TEXT("c")), 3 } };
	auto Ids = [&](R::ESort S)
	{
		FString Out;
		for (const FAshfallItemSpec* I : R::Sorted(Items, S, [&Counts](FName Id) { return Counts.FindRef(Id); })) Out += I->Id.ToString();
		return Out;
	};
	TestEqualSensitive(TEXT("catalog"), Ids(R::ESort::Catalog), FString(TEXT("bac")));
	TestEqualSensitive(TEXT("names ignore case"), Ids(R::ESort::Name), FString(TEXT("abc")));
	TestEqualSensitive(TEXT("heaviest first, ties in catalog order"), Ids(R::ESort::Weight), FString(TEXT("abc")));
	TestEqualSensitive(TEXT("most carried first, ties in catalog order"), Ids(R::ESort::Count), FString(TEXT("bca")));
	TestTrue(TEXT("Count wraps to Catalog"), R::NextSort(R::ESort::Count) == R::ESort::Catalog);

	FAshfallItemSpec T;
	T.Tags = { TEXT("weapon"), TEXT("weapon:primary") };
	TestEqualSensitive(TEXT("primary"), R::KindOf(T), FString(TEXT("Primary weapon")));
	T.Tags = { TEXT("consumable"), TEXT("medical") };
	TestEqualSensitive(TEXT("consumable"), R::KindOf(T), FString(TEXT("Consumable")));
	T.Tags = { TEXT("salvage"), TEXT("tier:1") };
	TestEqualSensitive(TEXT("salvage"), R::KindOf(T), FString(TEXT("Salvage")));
	T.Tags.Reset();
	TestEqualSensitive(TEXT("item"), R::KindOf(T), FString(TEXT("Item")));
	FAshfallCityCatalog Catalog;
	FString Error;
	if (FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), Catalog, Error))
	{
		for (const FAshfallItemSpec& Item : Catalog.Items)
		{
			TestFalse(Item.Id.ToString(), R::KindOf(Item).IsEmpty());
			TestTrue(Item.Id.ToString() + TEXT(" kind glyph exists in icons.json"), AshfallVector::Icon(R::KindIcon(Item)) != nullptr);
		}
	}
	else
	{
		AddError(TEXT("city_catalog.json: ") + Error);
	}
	// Filters.
	FAshfallItemSpec Mod;
	Mod.Tags = { TEXT("augmentation") };
	TestTrue(TEXT("augmentations under Mods"), R::FilterContains(TEXT("mods"), Mod));
	TestFalse(TEXT("not under Salvage"), R::FilterContains(TEXT("salvage"), Mod));
	TestTrue(TEXT("All holds everything"), R::FilterContains(TEXT("all"), Mod));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorBodyMap, "Ashfall.Ui.Anchor.BodyMapPartsForEverySlotAndBoxesNeverOverlapAtAnySize", AshfallTests::Flags)
bool FAshfallAnchorBodyMap::RunTest(const FString& Parameters)
{
	FAshfallCharacterCatalog Data;
	FString Error;
	if (!FAshfallCharacterCatalog::LoadFile(AshfallTests::PortData(TEXT("character_catalog.json")), Data, Error))
	{
		AddError(TEXT("character_catalog.json: ") + Error);
		return false;
	}
	TArray<FString> Implants, Armour;
	for (const FAshfallCharacterSlot& S : Data.Slots)
	{
		if (S.Section == TEXT("IMPLANTS")) Implants.Add(S.Id);
		if (S.Section == TEXT("ARMOUR") || S.Section == TEXT("STORAGE")) Armour.Add(S.Id);
	}
	TestTrue(TEXT("an eye slot after the head (LoadoutFixTests)"), Implants.IndexOfByKey(TEXT("implant_eye")) == Implants.IndexOfByKey(TEXT("implant_head")) + 1);
	FVector2f Uv;
	bool bRight = false;
	for (const FString& S : Implants) TestTrue(S + TEXT(" has a part on the figure"), R::BodyAnchor(S, true, Uv, bRight) && Uv.X >= 0.f && Uv.X <= 1.f && Uv.Y >= 0.f && Uv.Y <= 1.f);
	for (const FString& S : Armour) TestTrue(S + TEXT(" has a part on the figure"), R::BodyAnchor(S, false, Uv, bRight));
	TestTrue(TEXT("the eye is on the image's right, as Unity"), R::BodyAnchor(TEXT("implant_eye"), true, Uv, bRight) && bRight);
	for (const FVector2f Map : { FVector2f(440.f, 368.f), FVector2f(440.f, 300.f), FVector2f(360.f, 250.f), FVector2f(520.f, 500.f) })
	{
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const TArray<FString>& Slots = Pass == 0 ? Implants : Armour;
			const FBox2f Figure(FVector2f(Map.X * 0.35f, 8.f), FVector2f(Map.X * 0.65f, Map.Y - 8.f));
			const TArray<FAshfallBodyBox> Boxes = R::ArrangeBodyMap(Slots, Pass == 0, Map, Figure, 120.f, 52.f, 40.f, 8.f);
			TestEqual(TEXT("one box per slot"), Boxes.Num(), Slots.Num());
			for (int32 I = 0; I < Boxes.Num(); ++I)
			{
				const FAshfallBodyBox& B = Boxes[I];
				TestTrue(B.Slot + TEXT(" leader starts on the box edge facing the figure"), FMath::IsNearlyEqual(B.LeaderStart.X, B.bRight ? B.Box.Min.X : B.Box.Max.X, 0.01f));
				TestTrue(B.Slot + TEXT(" dot on the figure"), Figure.ExpandBy(0.5f).IsInsideOrOn(B.Dot));
				TestTrue(B.Slot + TEXT(" box at least the minimum height"), B.Box.GetSize().Y >= 40.f - 0.01f);
				for (int32 J = I + 1; J < Boxes.Num(); ++J)
				{
					const FAshfallBodyBox& O = Boxes[J];
					const bool bOverlap = B.Box.Min.X < O.Box.Max.X - 0.01f && O.Box.Min.X < B.Box.Max.X - 0.01f && B.Box.Min.Y < O.Box.Max.Y - 0.01f && O.Box.Min.Y < B.Box.Max.Y - 0.01f;
					TestFalse(FString::Printf(TEXT("%s and %s at %.0fx%.0f"), *B.Slot, *O.Slot, Map.X, Map.Y), bOverlap);
				}
			}
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHudCompass, "Ashfall.Ui.Hud.CompassBearingsTapeMarkersHeadingsAndDistances", AshfallTests::Flags)
bool FAshfallHudCompass::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("north"), FMath::IsNearlyEqual(R::Bearing(0.f, 1.f), 0.f, 1e-4f));
	TestTrue(TEXT("east"), FMath::IsNearlyEqual(R::Bearing(1.f, 0.f), 90.f, 1e-4f));
	TestTrue(TEXT("south"), FMath::IsNearlyEqual(R::Bearing(0.f, -1.f), 180.f, 1e-4f));
	TestTrue(TEXT("west"), FMath::IsNearlyEqual(R::Bearing(-1.f, 0.f), 270.f, 1e-4f));
	TestTrue(TEXT("wraps through north"), FMath::IsNearlyEqual(R::Delta(350.f, 10.f), 20.f, 1e-4f));
	TestTrue(TEXT("and back"), FMath::IsNearlyEqual(R::Delta(10.f, 350.f), -20.f, 1e-4f));
	TestEqual(TEXT("2.5 px per degree"), R::PixelsPerDegree, 2.5f);
	TestEqual(TEXT("half span"), R::HalfSpan(640.f), 128.f);
	TestEqual(TEXT("centre"), R::TapeX(0.f, 640.f), 320.f);
	TestEqual(TEXT("left"), R::TapeX(-10.f, 640.f), 295.f);
	bool bOff = true;
	TestEqual(TEXT("on the tape"), R::MarkerX(40.f, 640.f, bOff), 420.f);
	TestFalse(TEXT("not off"), bOff);
	TestTrue(TEXT("held inside the right end"), FMath::IsNearlyEqual(R::MarkerX(170.f, 640.f, bOff), 640.f - R::CompassEdgeInset, 1e-3f) && bOff);
	TestTrue(TEXT("held inside the left end"), FMath::IsNearlyEqual(R::MarkerX(-170.f, 640.f, bOff), R::CompassEdgeInset, 1e-3f) && bOff);
	TestEqualSensitive(TEXT("heading"), R::HeadingText(314.2f), FString(TEXT("314°")));
	TestEqualSensitive(TEXT("heading wraps"), R::HeadingText(359.7f), FString(TEXT("000°")));
	TestEqualSensitive(TEXT("negative heading"), R::HeadingText(-5.f), FString(TEXT("355°")));
	TestEqualSensitive(TEXT("cardinal"), R::Cardinal(100.f), FString(TEXT("E")));
	TestEqualSensitive(TEXT("metres"), R::Distance(42.4f), FString(TEXT("42 m")));
	TestEqualSensitive(TEXT("kilometres"), R::Distance(1500.f), FString(TEXT("1.5 km")));
	TestEqualSensitive(TEXT("arm's length"), R::Distance(0.3f), FString(TEXT("< 1 m")));
	for (float M = 0.f; M < 3000.f; M += 7.3f)
	{
		const float N = M + 0.37f;
		TestEqual(FString::Printf(TEXT("keys follow the text at %.1f"), M), R::DistanceKey(M) == R::DistanceKey(N), R::Distance(M) == R::Distance(N));
	}
	TestEqual(TEXT("no distance"), R::DistanceKey(-1.f), -1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHudText, "Ashfall.Ui.Hud.PromptSplitsMissionChecklistAndTheFeedHoldsBackRepeats", AshfallTests::Flags)
bool FAshfallHudText::RunTest(const FString& Parameters)
{
	FString Key, Words;
	R::SplitPrompt(TEXT("E · Talk to Mira"), Key, Words);
	TestTrue(TEXT("key and words"), Key == TEXT("E") && Words == TEXT("Talk to Mira"));
	R::SplitPrompt(TEXT("Hold E · Cut the boiler (2.4 kg)"), Key, Words);
	TestTrue(TEXT("a held key"), Key == TEXT("E") && Words == TEXT("Hold · Cut the boiler (2.4 kg)"));
	R::SplitPrompt(TEXT("Picked clean · more scrap in 2 min"), Key, Words);
	TestTrue(TEXT("no key named, no cap"), Key.IsEmpty() && Words == TEXT("Picked clean · more scrap in 2 min"));
	R::SplitPrompt(TEXT("Boiler · stripped"), Key, Words);
	TestTrue(TEXT("a one-word title is not a key"), Key.IsEmpty());
	R::SplitPrompt(TEXT("Esc · Leave"), Key, Words);
	TestEqualSensitive(TEXT("named key"), Key, FString(TEXT("Esc")));
	TestTrue(TEXT("G"), R::IsKeyToken(TEXT("G")));
	TestFalse(TEXT("e"), R::IsKeyToken(TEXT("e")));
	TestFalse(TEXT("Pump"), R::IsKeyToken(TEXT("Pump")));

	TArray<FAshfallMissionLine> Lines;
	int32 More = 0;
	const FString First = R::SplitMission(TEXT("Collect for the Stabilised Pistol Grip:\n<color=#8C877A>• Scavenger's Broken Pistol 1/1</color>\n• Any servo 0/1\n• Scrap Alloy 0/2"), Lines, More);
	TestEqualSensitive(TEXT("first line"), First, FString(TEXT("Collect for the Stabilised Pistol Grip:")));
	TestEqual(TEXT("three rows"), Lines.Num(), 3);
	TestEqual(TEXT("none more"), More, 0);
	if (Lines.Num() == 3)
	{
		TestEqualSensitive(TEXT("tags stripped"), Lines[0].Text, FString(TEXT("Scavenger's Broken Pistol 1/1")));
		TestTrue(TEXT("done / not done"), Lines[0].bDone && !Lines[1].bDone && !Lines[2].bDone);
		TestTrue(TEXT("all counted"), Lines[0].bCounted && Lines[1].bCounted && Lines[2].bCounted);
	}
	R::SplitMission(TEXT("Gather:\n• A 0/1\n• B 0/1\n• C 0/1\n• D 0/1\n• E 0/1\n• F 0/1"), Lines, More);
	TestTrue(TEXT("the last row is for the rest"), Lines.Num() == R::MissionMaxLines - 1 && More == 3);
	R::SplitMission(TEXT("Gather:\n• A 0/1\n• B 0/1\n• C 0/1\n• D 0/1"), Lines, More);
	TestTrue(TEXT("exactly four fit"), Lines.Num() == 4 && More == 0);
	TestEqualSensitive(TEXT("one line"), R::SplitMission(TEXT("Talk to Brann at Salvage."), Lines, More), FString(TEXT("Talk to Brann at Salvage.")));
	TestEqual(TEXT("no rows"), Lines.Num(), 0);
	bool bCounted = false;
	TestTrue(TEXT("2/2 done"), R::LineDone(TEXT("Scrap Alloy 2/2"), bCounted) && bCounted);
	TestTrue(TEXT("over-collected"), R::LineDone(TEXT("Scrap Alloy 3 / 2"), bCounted));
	TestTrue(TEXT("1/2 not done"), !R::LineDone(TEXT("Scrap Alloy 1/2"), bCounted) && bCounted);
	TestTrue(TEXT("no count"), !R::LineDone(TEXT("Meet Ossa at the gate"), bCounted) && !bCounted);
	TestTrue(TEXT("either/or"), !R::LineDone(TEXT("Either/or"), bCounted) && !bCounted);
	TestEqualSensitive(TEXT("strip colour"), R::StripTags(TEXT("<color=#8C877A>Done 1/1</color>")), FString(TEXT("Done 1/1")));
	TestEqualSensitive(TEXT("strip bold"), R::StripTags(TEXT("<b>Space</b> fires")), FString(TEXT("Space fires")));
	TestEqualSensitive(TEXT("a bare angle bracket stays"), R::StripTags(TEXT("range < 30 m")), FString(TEXT("range < 30 m")));

	TestTrue(TEXT("radio repeat"), R::Repeats(TEXT("Warden Ossa: Past this wall, what you carry is what you can lose."), TEXT("Past this wall, what you carry is what you can lose.")));
	TestTrue(TEXT("notice repeat"), R::Repeats(TEXT("Map: Relay knoll marked on your map · M"), TEXT("Relay knoll marked on your map · M")));
	TestFalse(TEXT("nothing shown"), R::Repeats(TEXT("Lattice: REMOTE NODE DETECTED"), FString()));
	TestFalse(TEXT("too short to match"), R::Repeats(TEXT("Dev: Ok"), TEXT("Ok")));
	TestEqualSensitive(TEXT("counted"), R::Counted(TEXT("Dev: Weapon condition restored."), 4), FString(TEXT("Dev: Weapon condition restored.  ×4")));
	TestEqualSensitive(TEXT("once"), R::Counted(TEXT("Once"), 1), FString(TEXT("Once")));
	TestTrue(TEXT("developer line"), R::Developer(TEXT("Dev: survival food 85 water 85")));
	TestFalse(TEXT("player line"), R::Developer(TEXT("Ward: Welcome back to Ward.")));
	return true;
}

#endif
